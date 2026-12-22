"""Local hybrid search. Documents are untrusted text, never executable instructions."""
import os
import re
import sqlite3
from contextlib import closing
import numpy as np
from app.official import DATA
from app.index_careers import BLOCK

STOP=set('a about an am and are as at best beginner can career choose compare current demand do experience for from future get give guidance have help how i in india interview is job jobs learn me my need of or outlook pay plan please practice prepare projects requirements role roadmap salary should skill skills study the to want what which with work would vs internship internships readiness gap prerequisites available per week hours advanced'.split())


def terms(text):
    return list(dict.fromkeys(w for w in re.findall('[a-z0-9]+',text.lower()) if len(w)>1 and not w.isdigit() and w not in STOP))[:10]


def vector(db,text):
    words=terms(text)
    vec=np.zeros(384,dtype=np.float32)
    for (blob,) in db.execute('select embedding from vectors where word in ('+','.join('?'*len(words))+')',words):
        vec+=np.frombuffer(blob,dtype=np.float32)
    return vec/max(1e-8,float(np.linalg.norm(vec)))


def retrieve_evidence(query,limit=5,data=DATA,source_kind=None):
    words=terms(query)
    if re.search(r'outlook|future',query,re.I) and 'india' in query.lower():
        words=words+['india']
    empty={'status':'no_match','sources':[]}
    if not words or BLOCK.search(query):
        return empty
    path=data/'career.sqlite3'
    if not path.exists():
        return {'status':'not_indexed','sources':[]}
    kind=None
    for signal,name in [('intern','internships.csv'),('outlook|future','wef'),('nco|occupation code','nco'),('copa','copa'),('sewing','sewing'),('salary|pay range','posted_salary_samples.csv')]:
        if re.search(signal,query,re.I):
            kind=name
            break
    words=[w for w in words if w not in ('nco','nsqf','eligibility','qualification','code','occupation')] or words
    kind=source_kind or kind
    expr=' AND '.join('"'+w+'"' for w in words)
    with closing(sqlite3.connect(path)) as db:
        db.row_factory=sqlite3.Row
        q=vector(db,query)
        rows=db.execute('''SELECT rowid AS id,*,bm25(docs,8,1) AS score FROM docs WHERE docs MATCH ?
            AND (? IS NULL OR kind=?) ORDER BY score LIMIT 50''',(expr,kind,kind)).fetchall()
        ranked=[]
        for row in rows:
            if BLOCK.search(row['body']):continue
            score=-row['score']+2*float(q@vector(db,row['title']+' '+row['body']))
            ranked.append((score,dict(row)))
        sources=[]
        seen=set()
        for _,r in sorted(ranked,key=lambda pair:-pair[0]):
            key=(r['kind'],r['locator'].split(' §')[0])
            if key in seen:continue
            seen.add(key)
            body=r['body']
            phrase=' '.join(words)
            where=body.lower().find(phrase)
            offset=max(0,where-120)
            r['body']=body[offset:offset+650]
            r['version']=r['source']
            sources.append(r)
            if len(sources)>=limit:break
        if os.getenv('DATABASE_URL') and np.any(q) and sources:
            pg_rank(sources,q)
    return {'status':'ok' if sources else 'no_match','sources':sources}


def pg_locator(kind,locator,rowid):
    # External IDs can recur in one workbook. Keep the original ID and the local index row.
    return f"{kind}:{locator} [chunk {rowid}]"


def pg_rank(sources,q):
    import psycopg
    with psycopg.connect(os.environ['DATABASE_URL'],connect_timeout=4) as conn:
        ranks=dict(conn.execute("""SELECT locator,embedding <=> %s::vector FROM evidence_chunk
              WHERE embedding_model='career-ppmi-v1' AND locator=ANY(%s)""",
              (str(q.tolist()),[pg_locator(r['kind'],r['locator'],r['id']) for r in sources])))
    sources.sort(key=lambda r:ranks.get(pg_locator(r['kind'],r['locator'],r['id']),2))


def publish(data=DATA,limit=None):
    """Atomic replacement of the private SkillBridge index in a dedicated database."""
    import json
    import psycopg
    meta=json.loads((data/'career_manifest.json').read_text())
    with closing(sqlite3.connect(data/'career.sqlite3')) as db, psycopg.connect(os.environ['DATABASE_URL']) as conn:
        conn.execute("DELETE FROM evidence_chunk WHERE embedding_model='career-ppmi-v1'")
        for name,info in sorted(meta.items(),key=lambda pair:pair[1]['chunks']):
            sid=conn.execute("""INSERT INTO evidence_source(title,url,version,license,sha256) VALUES(%s,%s,%s,%s,%s)
               ON CONFLICT(url,version,sha256) DO UPDATE SET title=excluded.title RETURNING id""",
               (info.get('title',name),info.get('url','local:'+name),'career-v1',info['license'],info['sha256'])).fetchone()[0]
            from itertools import batched
            cursor=db.execute('select rowid,title,locator,body from docs where kind=? limit ?',(name,limit or -1))
            for number,batch in enumerate(batched(cursor,250)):
                if number%40==0: print(name, number*250, "chunks staged",flush=True)
                items=[]
                for rowid,title,locator,body in batch:
                    v=vector(db,title+' '+body)
                    items.append(dict(locator=pg_locator(name,locator,rowid),body=title+' '+body,
                                      embedding=json.dumps([round(float(x),5) for x in v])))
                conn.execute("""INSERT INTO evidence_chunk(source_id,locator,body,embedding,embedding_model)
                    SELECT %s,d.locator,d.body,d.embedding::vector,'career-ppmi-v1'
                    FROM jsonb_to_recordset(%s::jsonb) AS d(locator text,body text,embedding text)""",
                    (sid,json.dumps(items)))


if __name__=='__main__':
    publish()
