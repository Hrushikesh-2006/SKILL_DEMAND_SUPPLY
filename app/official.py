"""Download official documents for local use and validate the PMKVY table."""
import csv
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data'
CACHE = DATA/'private'
DOCS = {
    'plfs': ('MoSPI PLFS 2023–24, Table 17, age 15+, usual status (ps+ss)', 'https://mospi.gov.in/sites/default/files/publication_reports/AnnualReport_PLFS2023-24L2.pdf'),
    'nco': ('NCO 2015 occupations, DGE', 'https://dge.gov.in/sites/default/files/2024-05/National_Classification_of_Occupations_Vol_I-2015.pdf'),
    'pm': ('PMKVY trained/oriented, MSDE, 11 Feb 2026, Annexure II(a)', 'https://www.msde.gov.in/static/uploads/2026/02/ea9aeb01c84a5bfe4b5d18ae591224a0.pdf'),
    'copa': ('COPA Computer Operator and Programming Assistant, DGT CTS 3.0', 'https://dgt.gov.in/sites/default/files/2026-08/COPA_CTS3.0_NSQF-3.5.pdf'),
    'sewing': ('Sewing Technology, DGT CTS 2.0', 'https://dgt.gov.in/sites/default/files/2025-01/Sewing%20Technology_CTS2.0_NSQF-2.5.pdf'),
    'wef': ('World Economic Forum, Future of Jobs Report 2025, employer expectations', 'https://www.weforum.org/publications/the-future-of-jobs-report-2025/')
}


def pages(path):
    return subprocess.check_output(['pdftotext','-layout',str(path),'-']).decode().split('\f')


def training(path):
    import pdfplumber
    rows = []
    with pdfplumber.open(path,pages=list(range(4,16))) as pdf:
        for page in pdf.pages:
            for row in page.extract_tables()[0]:
                row = [' '.join((x or '').split()) for x in row]
                if row[0].lower().startswith('total'):
                    return rows
                if len(row)!=7 or row[0]=='TC State':
                    continue
                for year, cell in enumerate(row[2:],2020):
                    value = cell.replace(',','').replace(' ','')
                    if value in ('-', ''):
                        continue
                    rows.append(dict(state=row[0],district=row[1],year=f'{year}-{str(year+1)[2:]}',
                                     trained_or_oriented=int(value),page=page.page_number))
            page.flush_cache()
    return rows


def acquire():
    CACHE.mkdir(exist_ok=True)
    manifest = {}
    for key,(title,url) in DOCS.items():
        path = ROOT/'WEF_Future_of_Jobs_Report_2025.pdf' if key=='wef' else CACHE/(key+'.pdf')
        if key=='wef' and not path.exists():
            continue
        if not path.exists():
            tmp = path.with_suffix('.part')
            subprocess.run(['curl','-fsSL','--max-time','180','--retry','2',url,'-o',str(tmp)],check=True)
            if not tmp.read_bytes().startswith(b'%PDF'):
                raise ValueError(title)
            tmp.replace(path)
        content = pages(path)
        manifest[key] = dict(title=title,url=url,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                             license='Publisher terms, local reference only',pages=sum(bool(p.strip()) for p in content),
                             acquired=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat())
        if key=='plfs':
            page,table=next((n,p) for n,p in enumerate(content,1) if 'Table (17): Worker Population Ratio' in p and 'age group:15 years and above' in p)
            values={m[1].strip():float(m[2]) for m in re.finditer(r'^([A-Za-z &.()/-]+?) +(?:[0-9]+[.]\d +){5,8}([0-9]+[.]\d) *$',table,re.M)}
            if len(values)!=37 or values.get('all India')!=58.2:
                raise ValueError(f'PLFS Table 17 failed validation: {len(values)} rows')
            manifest[key].update(page=page,wpr_percent=values)
        if key in ('sewing','copa'):
            text = ' '.join(' '.join(content).split())
            manifest[key].update(level=re.search(r'NSQF LEVEL\s*[-–]\s*([0-9.]+)',text)[1],
                eligibility=re.search(r'Entry Qualification (Passed .*? examination)',text)[1],
                nos=sorted(set(re.findall(r'\b[A-Z]{2,5}/N\d{4}',text))),
                core_hours=1200 if re.search(r'Total\s+1200\b',text) else None)
    (DATA/'official.json').write_text(json.dumps(manifest,indent=2))
    rows = training(CACHE/'pm.pdf')
    totals = [sum(r['trained_or_oriented'] for r in rows if r['year'].startswith(str(y))) for y in range(2020,2025)]
    print(len(rows),totals)
    if totals != [1960776,616040,211170,539962,2038319] or len({(r['state'],r['district'],r['year']) for r in rows})!=len(rows):
        raise ValueError('District rows do not reconcile to published totals')
    with (DATA/'pmkvy.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    acquire()
