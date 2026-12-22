"""Clean user-provided India job, skill-demand and salary datasets using stdlib only."""
import ast, csv, json, re, hashlib
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'; DATA.mkdir(exist_ok=True)
SOURCE=ROOT/'final_cleaned_dataset.xls'

def norm(s):
    s=(s or '').strip().casefold()
    s=re.sub(r'\s+',' ',s)
    return s

SKILL_ALIASES={
    'py':'Python','python 3':'Python','python3':'Python','structured query language':'SQL',
    'nlp':'Natural Language Processing','natural language processing':'Natural Language Processing',
    'ml':'Machine Learning','machine learning':'Machine Learning',
    'ai':'Artificial Intelligence','artificial intelligence':'Artificial Intelligence',
    'gen ai':'Generative AI','genai':'Generative AI','generative ai':'Generative AI',
    'llm':'Large Language Models','llms':'Large Language Models','large language models':'Large Language Models',
    'powerbi':'Power BI','power bi':'Power BI','amazon web services':'AWS',
    'ms excel':'Microsoft Excel','microsoft excel':'Microsoft Excel',
    'tensorflow':'TensorFlow','pytorch':'PyTorch','scikit learn':'scikit-learn','scikit-learn':'scikit-learn',
    'javascript':'JavaScript','typescript':'TypeScript','ci cd':'CI/CD','ci/cd':'CI/CD',
    'k8s':'Kubernetes','microsoft azure':'Microsoft Azure','azure':'Microsoft Azure','google cloud platform':'Google Cloud Platform','gcp':'Google Cloud Platform',
    'html':'HTML','css':'CSS','api':'API','apis':'APIs','rest api':'REST API','rest apis':'REST APIs','git':'Git','github':'GitHub','node js':'Node.js','node.js':'Node.js',
    'mysql':'MySQL','postgresql':'PostgreSQL','mongodb':'MongoDB','nosql':'NoSQL','c++':'C++','c#':'C#','.net':'.NET','php':'PHP','r':'R','java':'Java','react':'React','angular':'Angular','vue js':'Vue.js','vue.js':'Vue.js',
    'devops':'DevOps','sre':'SRE','qa':'QA','ui':'UI','ux':'UX','excel':'Microsoft Excel','microsoft excel':'Microsoft Excel','powerpoint':'PowerPoint','sharepoint':'SharePoint',
    'ios':'iOS','android':'Android','kotlin':'Kotlin','swift':'Swift','figma':'Figma','jira':'Jira','salesforce':'Salesforce','sap':'SAP'
}

def canonical_skill(value):
    value=re.sub(r'\s+',' ',value.strip())
    key=norm(value)
    return SKILL_ALIASES.get(key,value.title())

def clean_cell(s):
    s=(s or '').replace('\ufeff','').replace('�','–').strip()
    if s.casefold() in {'not disclosed','not available','n/a','na','none','null','-',''}: return ''
    return re.sub(r'\s+',' ',s)

def parse_skills(raw):
    raw=clean_cell(raw)
    if not raw: return []
    try:
        parsed=ast.literal_eval(raw)
        if isinstance(parsed,(list,tuple,set)): vals=parsed
        else: vals=re.split(r'[,;|]',raw)
    except Exception: vals=re.split(r'[,;|]',raw)
    out=[]; seen=set()
    for v in vals:
        v=canonical_skill(clean_cell(str(v)).strip(' []\'"'))
        k=norm(v)
        if v and k not in seen:
            seen.add(k); out.append(v)
    return out

def monthly_salary(raw):
    s=clean_cell(raw)
    if not s or not re.search(r'lacs?|lakhs?|crore|\bcr\b|\bpa\b|annum|per annum|monthly|per month|\bpm\b',s,re.I): return ('','','')
    matches=list(re.finditer(r'\d[\d,]*(?:\.\d+)?',s))
    if not matches:return ('','','')
    vals=[]
    for i,m in enumerate(matches[:2]):
        end=matches[i+1].start() if i+1<len(matches) else len(s)
        tail=s[m.end():end].lower()
        unit=re.search(r'crore|\bcr\b|lacs?|lakhs?|\bk\b',tail,re.I)
        n=float(m.group().replace(',',''))
        # An explicit large rupee amount in a mixed range (e.g. 50,000-1 Lacs)
        # is already INR; otherwise a trailing range unit applies to both ends.
        if not unit and n >= 1000:
            vals.append(n)
            continue
        if not unit: unit=re.search(r'crore|\bcr\b|lacs?|lakhs?|\bk\b',s,re.I)
        u=unit.group().lower() if unit else ''
        if re.search(r'crore|\bcr\b',u): n*=10000000
        elif re.search(r'lac|lakh',u): n*=100000
        elif u=='k': n*=1000
        vals.append(n)
    lo,hi=(vals[0],vals[-1]) if len(vals)>1 else (vals[0],vals[0])
    if re.search(r'\bpa\b|annum|per annum',s,re.I): lo/=12; hi/=12
    elif not re.search(r'monthly|per month|\bpm\b',s,re.I): return ('','','')
    return (round(lo),round(hi),round((lo+hi)/2))

with SOURCE.open(encoding='utf-8-sig',newline='') as f: raw=list(csv.DictReader(f))
clean=[]; malformed_repaired=0; bad_salary=0; rows_missing_title=0
for row_number,r in enumerate(raw):
    title=clean_cell(r.get('Title')); employer=clean_cell(r.get('Company'))
    experience=clean_cell(r.get('Experience')); salary=clean_cell(r.get('Salary'))
    location=clean_cell(r.get('Location')); skills_raw=r.get('Skills',''); posted=clean_cell(r.get('Job_Post_Date'))
    site=clean_cell(r.get('Job_Site_Name'))
    # The complete raw LinkedIn export is imported separately; the combined file
    # contains only a partial, ID-free subset of its records.
    if site.casefold()=='linkedin':
        continue
    # Repair clear unquoted-comma title shifts seen in Indeed records only.
    if site.casefold()=='indeed' and not experience and re.fullmatch(r'\d+(?:\s*[-–]\s*\d+|\+?)\s*(?:yrs?|years?)',salary,re.I) and location=='' and re.fullmatch(r'[A-Za-z][A-Za-z .()\-]+',clean_cell(skills_raw)) and posted.startswith('['):
        title=(title+' '+employer).strip(); employer=''; experience=salary; salary=''; location=clean_cell(skills_raw); skills_raw=posted; posted=''; malformed_repaired+=1
    if not title: rows_missing_title+=1; continue
    # Drop Excel-export index columns accidentally included in source records.
    skills=parse_skills(skills_raw)
    salary=clean_cell(salary)
    sal_low,sal_high,sal_mid=monthly_salary(salary)
    if salary and not sal_mid: bad_salary+=1; salary=''
    # Split hybrid prefix without asserting the location is a city/state.
    loc=re.sub(r'^(?:hybrid|remote|work from home)\s*[-,:]?\s*','',location,flags=re.I).strip()
    loc_parts=[x.strip() for x in re.split(r'\s*,\s*',loc) if x.strip()]
    city=loc_parts[0] if len(loc_parts)==1 and not re.search(r'\bIndia\b',loc_parts[0],re.I) else ''
    disclosed=bool(sal_mid)
    category=clean_cell(r.get('Role_Category'))
    payload='|'.join(norm(x) for x in (title,employer,experience,salary,location,','.join(skills),site,posted))
    if site.casefold()=='linkedin': payload+='|row:'+str(row_number)
    record_id=hashlib.sha1(payload.encode()).hexdigest()[:16]
    clean.append({'posting_id':record_id,'source':site or 'unknown','source_dataset':'final_cleaned_dataset.xls','posted_age_raw':posted,'employer':employer,'role':title,'role_category':category,'job_description':'','tags_and_skills':' | '.join(skills),'location_raw':location,'city':city,'state':'','district':'','experience_band':experience,'salary_original':salary,'salary_min_inr_month':sal_low,'salary_max_inr_month':sal_high,'salary_monthly_inr':sal_mid,'salary_disclosed':disclosed,'currency':'INR','source_url':'','nco_code':'','nsqf_level':''})
# Only remove exact normalized duplicates across fields; preserve source-specific ads otherwise.
seen=set(); dedup=[]
for r in clean:
    k=tuple(norm(r[c]) for c in ('role','employer','experience_band','salary_original','location_raw','tags_and_skills','source','posted_age_raw'))
    if r['source'].casefold()=='linkedin': k+=(r['posting_id'],)
    if k in seen: continue
    seen.add(k); dedup.append(r)
fields=list(dedup[0]) if dedup else []
with (DATA/'job_postings.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(dedup)

# Clean aggregate skills demand without blending it with row-level job-board counts.
with (ROOT/'skills-demand-india.csv').open(encoding='utf-8-sig',newline='') as f: skillrows=list(csv.DictReader(f))
with (DATA/'skill_demand_benchmarks.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['skill','active_jobs','share_of_tech_jobs_pct','as_of','window_days','source_url','attribution']);w.writeheader()
    for x in skillrows:w.writerow({'skill':clean_cell(x.get('skill')),'active_jobs':x.get('active_jobs'),'share_of_tech_jobs_pct':x.get('share_of_tech_jobs_pct'),'as_of':x.get('as_of'),'window_days':x.get('window_days'),'source_url':x.get('page_url'),'attribution':x.get('attribution')})
# Convert stated salary quartiles from LPA to INR/month; preserve sample/window/source.
with (ROOT/'tech-salaries-stated-india.csv').open(encoding='utf-8-sig',newline='') as f: payrows=list(csv.DictReader(f))
with (DATA/'salary_benchmarks.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['group_type','group','stated_salaries','lower_quartile_lpa','median_lpa','upper_quartile_lpa','lower_quartile_inr_month','median_inr_month','upper_quartile_inr_month','as_of','window_days','attribution']);w.writeheader()
    for x in payrows:
      vals={k:clean_cell(x.get(k)) for k in ('lower_quartile_lpa','median_lpa','upper_quartile_lpa')}
      conv={k.replace('_lpa','_inr_month'):round(float(v)*100000/12,2) if v else '' for k,v in vals.items()}
      w.writerow({'group_type':clean_cell(x.get('group_type')),'group':clean_cell(x.get('group')),'stated_salaries':x.get('stated_salaries'),'lower_quartile_lpa':vals['lower_quartile_lpa'],'median_lpa':vals['median_lpa'],'upper_quartile_lpa':vals['upper_quartile_lpa'],**conv,'as_of':x.get('as_of'),'window_days':x.get('window_days'),'attribution':x.get('attribution')})
summary={'raw_combined_rows':len(raw),'normalized_before_dedup':len(clean),'deduplicated_rows':len(dedup),'exact_duplicates_removed':len(clean)-len(dedup),'indeed_title_comma_repairs':malformed_repaired,'missing_titles_dropped':rows_missing_title,'invalid_salary_values_cleared':bad_salary,'job_board_sources':dict(Counter(x['source'] for x in dedup)),'salary_disclosed_rows':sum(bool(x['salary_monthly_inr']) for x in dedup),'skill_demand_rows':len(skillrows),'salary_benchmark_rows':len(payrows)}
(DATA/'cleaning_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))

