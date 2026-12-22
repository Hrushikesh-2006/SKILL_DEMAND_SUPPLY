"""Prepare private sources without unpacking code, configuration, or nested paths."""
import argparse
import hashlib
import shutil
import subprocess
import sys
import zipfile
from app.official import ROOT


def extract(filename, root=ROOT):
    with zipfile.ZipFile(filename) as archive:
        if sum(i.file_size for i in archive.infolist())>600_000_000:
            raise ValueError('Unexpected archive size')
        for entry in archive.infolist():
            name=entry.filename
            if '/' in name or '\\' in name or ':' in name or name.startswith('.'):
                continue
            if not name.endswith(('.csv','.xlsx','.xls','.pdf','.jsonl')):
                continue
            target=root/name
            if target.exists():
                with target.open('rb') as old, archive.open(entry) as new:
                    if hashlib.file_digest(old,'sha256').digest()!=hashlib.file_digest(new,'sha256').digest():
                        raise ValueError(f'Existing file differs: {name}')
                continue
            with archive.open(entry) as source, target.open('xb') as output:
                shutil.copyfileobj(source,output)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('archive',nargs='?')
    parser.add_argument('--official',action='store_true',help='Download official sources for private use')
    parser.add_argument('--analysis',action='store_true',help='Evaluate historical pay and generate Power BI tables')
    args=parser.parse_args()
    if args.archive:
        extract(args.archive)
    stages=['clean_all_sources','build_source_manifest']
    if args.official:
        stages+=['official','trades','additional_sources']
    stages+=['index_careers']
    if args.analysis:
        stages+=['build_forecasts','build_powerbi_exports']
    for stage in stages:
        options=['--download-only'] if stage=='additional_sources' else []
        subprocess.run([sys.executable,'-m','app.'+stage,*options],cwd=ROOT,check=True)
