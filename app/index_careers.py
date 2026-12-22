"""Private, reproducible FTS5 corpus and local distributional word vectors."""
import csv
import hashlib
import html
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
import numpy as np
from app.official import CACHE, DATA, ROOT, pages

TABLES = {
    'job_postings.csv': ('posting_id','role','city experience_band tags_and_skills job_description'),
    'internships.csv': ('internship_id','role','location skills duration_raw'),
    'posted_salary_samples.csv': ('posting_id','job_title','city seniority experience_band posted_month salary_mid_inr_month')
}
BLOCK = re.compile(r'ignore (?:all |the )?(?:previous|prior)|system prompt|developer message|<script|follow these instructions|reveal (?:your|the) password',re.I)


def clean(text):
    text = html.unescape(text or '')
    if BLOCK.search(text):
        return ''
    return ' '.join(re.sub('<[^>]*>', ' ', text).split())


def chunks(text):
    words = clean(text).split()
    for i in range(0,len(words),125):
        yield ' '.join(words[i:i+150])
        if i+150>=len(words):
            break


def observations(path):
    key,title,fields = TABLES[path.name]
    with path.open(encoding='utf-8-sig') as fp:
        for row in csv.DictReader(fp):
            if not row[key] or not clean(row[title]):
                continue
            label = clean(row[title])[:130]
            text = ' · '.join(f'{f}: {clean(row[f])}' for f in fields.split() if clean(row.get(f)))
            for i,body in enumerate(chunks(text),1):
                yield (label,body,path.name,row[key]+f' §{i}',row.get('source_url',''),row.get('source_dataset') or row.get('source') or path.name)


def distribution(db):
    # PPMI over title/skill contexts. Keep frequent anchors, no external model downloads.
    def contexts():
        for title,body in db.execute("select title,body from docs where kind='job_postings.csv' and locator like '% §1'"):
            yield set(re.findall('[a-z]{3,}',(title+' '+body.partition('job_description:')[0]).lower()))-{'tags','skills','and','the','city','yrs','experience','band'}
    counts=Counter(t for group in contexts() for t in group)
    vocab={w:i for i,(w,n) in enumerate(counts.most_common(5000)) if n>=5}
    matrix=np.zeros((len(vocab),384),dtype=np.float32)
    for group in contexts():
        ids=[vocab[t] for t in group if t in vocab]
        if ids:
            matrix[np.ix_(ids,[i for i in ids if i<384])]+=1
    if matrix.sum():
        ratio=matrix*matrix.sum()/np.maximum(1,matrix.sum(0)*matrix.sum(1)[:,None])
        matrix=np.log(np.maximum(1,ratio))
        matrix/=np.maximum(1e-8,np.linalg.norm(matrix,axis=1,keepdims=True))
    db.executemany('insert into vectors values(?,?)',((w,matrix[i].tobytes()) for w,i in vocab.items()))


def build(data=DATA):
    tmp=data/'career.sqlite3.new'
    tmp.unlink(missing_ok=True)
    metadata={}
    with closing(sqlite3.connect(tmp)) as db:
        db.executescript("""
          CREATE VIRTUAL TABLE docs USING fts5(title,body,kind UNINDEXED,locator UNINDEXED,url UNINDEXED,source UNINDEXED);
          CREATE TABLE vectors(word TEXT PRIMARY KEY, embedding BLOB);
        """)
        for name in TABLES:
            path=data/name
            if path.exists():
                with path.open('rb') as stream:
                    metadata[name]=dict(sha256=hashlib.file_digest(stream,'sha256').hexdigest(),license='Local only, see underlying source terms')
                db.executemany('INSERT INTO docs VALUES(?,?,?,?,?,?)',observations(path))
                print('Indexed',name,flush=True)
        if (data/'official.json').exists():
            for key,info in json.loads((data/'official.json').read_text()).items():
                if key in ('pm','plfs'):
                    continue
                path=ROOT/'WEF_Future_of_Jobs_Report_2025.pdf' if key=='wef' else CACHE/(key+'.pdf')
                if hashlib.sha256(path.read_bytes()).hexdigest()!=info['sha256']:
                    raise ValueError('Recheck document: '+key)
                metadata[key]=info
                for page,text in enumerate(pages(path),1):
                    for i,body in enumerate(chunks(text),1):
                        db.execute('INSERT INTO docs VALUES(?,?,?,?,?,?)',(info['title'],body,key,f'PDF p. {page} §{i}',info['url'],info['title']))
        if (data/'supplement.json').exists():
            from app.additional_sources import index
            index(db,json.loads((data/'supplement.json').read_text(encoding='utf-8')),metadata)
        distribution(db)
        for key,count in db.execute('SELECT kind,count(*) FROM docs GROUP BY kind'):
            metadata[key]['chunks']=count
            print(key,count,flush=True)
        db.commit()
    tmp.replace(data/'career.sqlite3')
    (data/'career_manifest.json').write_text(json.dumps(metadata,indent=2))


if __name__=='__main__':
    build()
