"""Download official editions or use cached private files, then verify coverage."""
import hashlib
import html
import json
import re
import sqlite3
import subprocess
from contextlib import closing
from datetime import datetime, timezone
from app.official import CACHE, DATA, pages

ANNUAL = 'https://www.mospi.gov.in/uploads/publications_reports/publications_reports1780040415321_0624fb13-fb47-40bc-b470-7c7e9635c3ef_PLFS_2025_F_REV_29052026.pdf'
QUARTER = 'https://mospi.gov.in/uploads/publications_reports/publications_reports1794297172776_05eae330-7f2d-45ec-84c5-07031201ecf1_PLFS_QB_July-Sept_2026_m.pdf'
PIB = 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2297203&lang=2&reg=3'
NQR = 'https://kaushalverse.ncvet.gov.in/homepage/qualification-details?id=1CSSbH4c2izLLxpygSrMHw%3D%3D'
# Factual summary transcribed from NCVET's rendered public register.
AI = {
    'title':'Artificial Intelligence Application Developer',
    'code':'QG-4.5-IT-05318-2026-V1-NIELIT','level':4.5,'hours':540,'credits':18,
    'approved':'2026-07-22','valid_to':'2029-07-22','url':NQR,
    'eligibility':'One year of undergraduate study, or a completed three-year diploma after class 10, or a two-year diploma after class 12. Alternatively, a relevant NSQF 4 qualification plus 18 months of relevant experience.',
    'modules':{'Python programming':60,'Python for data science':60,'Analysis and visualization':90,
               'Machine learning basics':30,'Model evaluation':90,'Deep learning and generative AI':60,
               'Employability':60,'AI application implementation':90}
}


def fetch(name,url):
    path=CACHE/name
    if not path.exists():
        tmp=path.with_suffix('.download')
        subprocess.run(['curl','-fsSL','--retry','2','--max-time','240',url,'-o',str(tmp)],check=True)
        if path.suffix=='.pdf':
            pages(tmp)
        tmp.replace(path)
    return path,dict(url=url,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                     acquired=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),
                     license='Publisher terms, local reference only')


def wpr(path,table,expected,total):
    for number,page in enumerate(pages(path),1):
        if f'Table ({table}): Worker Population Ratio' not in page or '15 years and above' not in page:
            continue
        values={m[1].strip().replace('all-India','all India'):float(m[2]) for m in re.finditer(
            r'^([A-Za-z &.()/-]+?) +(?:[0-9]+[.]\d +){5,8}([0-9]+[.]\d) *$',page,re.M)}
        if len(values)==expected and values.get('all India')==total and all(0<=v<=100 for v in values.values()):
            return dict(page=number,table=table,wpr_percent=values)
    raise ValueError('PLFS table layout or national ratio changed')


def training_tables(source):
    tables={}
    for table in re.findall('<table.*?</table>',source,re.S):
        rows=[[' '.join(html.unescape(re.sub('<[^>]+>',' ',cell)).split())
               for cell in re.findall('<td.*?</td>',row,re.S)] for row in re.findall('<tr.*?</tr>',table,re.S)]
        if len(rows)<3 or not rows[0] or rows[0][0] not in ('State','Sector') or rows[1]!=['Trained','Certified']*4:
            continue
        scope=rows[0][0]
        if rows[0][1:]!=['FY-23-24','FY-24-25','FY-25-26','FY-26-27'] or rows[-1][0]!='Total':
            raise ValueError('PMKVY columns changed')
        values={}
        for row in rows[2:]:
            if len(row)!=9 or row[0] in values:
                raise ValueError('Invalid PMKVY row')
            values[row[0]]={f'20{23+i}-{24+i}':[int(x.replace(',','')) for x in row[1+2*i:3+2*i]] for i in range(4)}
        totals=values.pop('Total')
        diffs={year:[n-sum(item[year][i] for item in values.values()) for i,n in enumerate(pair)]
               for year,pair in totals.items()}
        gaps={k:v for k,v in diffs.items() if any(v)}
        if gaps!=({'2024-25':[120,0]} if scope=='State' else {}):
            raise ValueError('Unexpected PMKVY discrepancy')
        tables[scope]=dict(items=values,published=totals,differences=gaps)
    if set(tables)!={'State','Sector'} or tables['State']['published']!=tables['Sector']['published']:
        raise ValueError('PMKVY annexures missing or inconsistent')
    return tables


def outcomes(content):
    result=[]
    for page,text in enumerate(content,1):
        line=' '.join(text.split())
        section=re.search(r'5\.1\s*LEARNING OUTCOMES?',line,re.I)
        if section:
            for body,refs in re.findall(r'(?:^| )\d+\.\s+(.{8,250}?)\s*\(NOS\s*:\s*([^)]*)\)',line[section.end():],re.I):
                codes=re.findall(r'\b[A-Z]{2,5}/N\d{4}',refs)
                if codes:
                    result.append(dict(text=body,codes=codes,page=page))
            break
    return result


def acquire():
    CACHE.mkdir(exist_ok=True)
    data={'ai':AI,'courses':{}}
    for name,url,table,n,value,label in [
        ('annual',ANNUAL,'17.0',37,57.4,'2025 · usual status (ps+ss)'),
        ('quarter',QUARTER,'3',23,52.7,'Jul–Sep 2026 · current weekly status')]:
        path,meta=fetch(name+'.pdf',url)
        data[name]=dict(**meta,**wpr(path,table,n,value),label=label)
    path,meta=fetch('pib.html',PIB)
    data['training']=dict(**meta,as_of='2026-06-30',**training_tables(path.read_text(encoding='utf-8')))
    register=json.loads((DATA/'trades.json').read_text(encoding='utf-8'))
    for item in register['items']:
        code=item['number']
        if code not in {'22','68','76','80','95','98','113','136','138'}:
            continue
        name=item['trade'].replace('Assitant','Assistant')
        path,meta=fetch(code+'.pdf',item['url'])
        content=pages(path)
        text=' '.join(' '.join(content).split())
        if len(text)<10000 or name.lower().split()[0] not in text.lower():
            raise ValueError('Check DGT syllabus for '+name)
        nos=sorted(set(re.findall(r'\b[A-Z]{2,5}/N\d{4}',text)))
        data['courses']['cts'+code]=dict(**meta,title=name,level=item['level'],duration=item['duration'],
            eligibility=item['eligibility'],outcomes=outcomes(content),nos=nos,number=code,register=register['url'])
    if len(data['courses'])!=9:
        raise ValueError('DGT catalogue changed')
    (DATA/'supplement.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    return data


def index(db,data,manifest):
    from app.index_careers import chunks
    for kind,info in data['courses'].items():
        path=CACHE/(info['number']+'.pdf')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=info['sha256']:
            raise ValueError('Check DGT checksum')
        manifest[kind]=dict(info)
        for number,page in enumerate(pages(path),1):
            for i,body in enumerate(chunks(page),1):
                db.execute('INSERT INTO docs VALUES(?,?,?,?,?,?)',(info['title'],body,kind,f'PDF p. {number} §{i}',info['url'],'DGT CTS'))
    ai=data['ai']
    if sum(ai['modules'].values())!=ai['hours']:
        raise ValueError('NCVET module hours disagree')
    body=json.dumps(ai,sort_keys=True)
    manifest['ncvet']=dict(title=ai['title'],url=ai['url'],sha256=hashlib.sha256(body.encode()).hexdigest(),
                           license='NCVET public register factual summary')
    db.execute('INSERT INTO docs VALUES(?,?,?,?,?,?)',(ai['title'],body,'ncvet',ai['code'],ai['url'],'NCVET · NIELIT'))


def refresh():
    data=acquire()
    path=DATA/'career_manifest.json'
    manifest=json.loads(path.read_text(encoding='utf-8'))
    with closing(sqlite3.connect(DATA/'career.sqlite3')) as db:
        with db:
            db.execute("DELETE FROM docs WHERE kind LIKE 'cts%' OR kind='ncvet'")
            index(db,data,manifest)
            for key,count in db.execute('SELECT kind,count(*) FROM docs GROUP BY kind'):
                manifest[key]['chunks']=count
                print(key,count)
    path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--download-only',action='store_true')
    if parser.parse_args().download_only:
        acquire()
    else:
        refresh()
