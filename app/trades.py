"""Acquire the DGT CTS register. Preserve the authority's own eligibility wording."""
import html
import hashlib
import json
import re
import subprocess
from datetime import datetime,timezone
from urllib.parse import urljoin,urlparse
from app.official import DATA,CACHE

URL='https://dgt.gov.in/en/cts-details'


def catalogue():
    CACHE.mkdir(exist_ok=True)
    path=CACHE/'trades.html'
    if not path.exists():
        subprocess.run(['curl','-fsSL','--retry','2','--max-time','120',URL,'-o',str(path)],check=True)
    items=[]
    for row in re.findall('<tr[^>]*>(.*?)</tr>',path.read_text(),re.S):
        cells=re.findall('<td[^>]*>(.*?)</td>',row,re.S)
        if len(cells)!=10:
            continue
        fields=[' '.join(html.unescape(re.sub('<[^>]+>','',c)).split()) for c in cells]
        number,sector,trade,_,eligibility,category,batch,level,duration,approval=fields
        match=re.search('href="([^"]+)"',cells[3])
        link=urljoin(URL,match[1]) if match else URL
        if urlparse(link).hostname!='dgt.gov.in' or urlparse(link).scheme!='https':
            link=URL
        items.append(dict(number=number,sector=sector,trade=trade,eligibility=eligibility,
                          category=category,batch=batch,level=level,duration=duration,approval=approval,url=link))
    if not items or len({r['number'] for r in items})!=len(items):
        raise ValueError('Check DGT register layout')
    result=dict(title='Directorate General of Training · CTS',url=URL,
                acquired=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),
                license='Local reference only, publisher terms',sha256=hashlib.sha256(path.read_bytes()).hexdigest(),items=items)
    (DATA/'trades.json').write_text(json.dumps(result,indent=2))
    print(len(items),'CTS entries across',len({r['sector'] for r in items}),'sectors')


if __name__=='__main__':
    catalogue()
