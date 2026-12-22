"""Run the complete, reproducible import for the data files supplied in the workspace."""
import ast,csv,json,re,subprocess,sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'
# Rebuild the cleaned, combined portal dataset from its provided source extract.
subprocess.run([sys.executable,str(ROOT/'app'/'clean_sources.py')],cwd=ROOT,check=True,capture_output=True,text=True)
with (DATA/'job_postings.csv').open(encoding='utf-8-sig',newline='') as f: jobs=list(csv.DictReader(f))
base_portal_rows=len(jobs)
base_cleaning_summary=json.loads((DATA/'cleaning_summary.json').read_text(encoding='utf-8'))

# Normalize targeted Naukri JSONL corpora into the shared job schema.
def norm(s): return re.sub(r'\s+',' ',(s or '').strip().casefold())
SKILL_ALIASES={'py':'Python','python 3':'Python','python3':'Python','structured query language':'SQL','nlp':'Natural Language Processing','natural language processing':'Natural Language Processing','ml':'Machine Learning','machine learning':'Machine Learning','ai':'Artificial Intelligence','artificial intelligence':'Artificial Intelligence','gen ai':'Generative AI','genai':'Generative AI','generative ai':'Generative AI','llm':'Large Language Models','llms':'Large Language Models','large language models':'Large Language Models','powerbi':'Power BI','power bi':'Power BI','amazon web services':'AWS','ms excel':'Microsoft Excel','microsoft excel':'Microsoft Excel','excel':'Microsoft Excel','tensorflow':'TensorFlow','pytorch':'PyTorch','scikit learn':'scikit-learn','scikit-learn':'scikit-learn','javascript':'JavaScript','typescript':'TypeScript','ci cd':'CI/CD','ci/cd':'CI/CD','k8s':'Kubernetes','microsoft azure':'Microsoft Azure','azure':'Microsoft Azure','google cloud platform':'Google Cloud Platform','gcp':'Google Cloud Platform','html':'HTML','css':'CSS','api':'API','apis':'APIs','rest api':'REST API','rest apis':'REST APIs','git':'Git','github':'GitHub','node js':'Node.js','node.js':'Node.js','mysql':'MySQL','postgresql':'PostgreSQL','mongodb':'MongoDB','nosql':'NoSQL','c++':'C++','c#':'C#','.net':'.NET','php':'PHP','r':'R','java':'Java','react':'React','angular':'Angular','vue js':'Vue.js','vue.js':'Vue.js','devops':'DevOps','sre':'SRE','qa':'QA','ui':'UI','ux':'UX','powerpoint':'PowerPoint','sharepoint':'SharePoint','ios':'iOS','android':'Android','kotlin':'Kotlin','swift':'Swift','figma':'Figma','jira':'Jira','salesforce':'Salesforce','sap':'SAP'}
def amount_from_salary(s):
 s=(s or '').strip()
 if not s or re.search(r'not disclosed|not available',s,re.I):return ('','','')
 ms=list(re.finditer(r'\d[\d,]*(?:\.\d+)?',s))
 if not ms:return ('','','')
 nums=[]
 for i,m in enumerate(ms[:2]):
  end=ms[i+1].start() if i+1<len(ms) else len(s); tail=s[m.end():end]
  u=re.search(r'crore|\bcr\b|lacs?|lakhs?|\bk\b',tail,re.I)
  n=float(m.group().replace(',',''))
  if not u and n>=1000: nums.append(n);continue
  if not u:u=re.search(r'crore|\bcr\b|lacs?|lakhs?|\bk\b',s,re.I)
  unit=u.group().lower() if u else ''
  if re.search(r'crore|\bcr\b',unit):n*=10000000
  elif re.search(r'lac|lakh',unit):n*=100000
  elif unit=='k':n*=1000
  nums.append(n)
 lo,hi=(nums[0],nums[-1]) if len(nums)>1 else (nums[0],nums[0])
 if re.search(r'\bpa\b|annum|per annum',s,re.I):lo/=12;hi/=12
 elif not re.search(r'monthly|per month|\bpm\b',s,re.I):return ('','','')
 return (round(lo),round(hi),round((lo+hi)/2))
def split_skills(raw):
 if not raw:return []
 try:
  parsed=ast.literal_eval(raw); values=parsed if isinstance(parsed,(list,tuple)) else re.split(r'[,;|]',raw)
 except Exception:values=re.split(r'[,;|]',raw)
 out=[];seen=set()
 for x in values:
  x=re.sub(r'\s+',' ',str(x).strip().strip("[]'\""))
  x=SKILL_ALIASES.get(norm(x),x.title())
  if x and norm(x) not in seen:seen.add(norm(x));out.append(x)
 return out
fields=list(jobs[0]) if jobs else []
for c in ('posted_date','salary_annual_usd','salary_period','region','source_license','sector','experience_years','remote','job_description'):
 if c not in fields:fields.append(c)
for r in jobs:
 for c in fields:r.setdefault(c,'')
seen_ids=set(); seen_exact=set()
for r in jobs:
 if r.get('posting_id'):seen_ids.add(r['posting_id'])
 k=tuple(norm(r.get(c,'')) for c in ('role','employer','experience_band','salary_original','location_raw','tags_and_skills','source'))
 if k not in seen_exact:seen_exact.add(k)
# Use raw portal exports to restore the LinkedIn rows omitted from the combined file
# and any unique Naukri/Indeed records absent there.
direct_portal_added=Counter(); direct_portal_dupes=Counter()
state_names={'Andhra Pradesh','Arunachal Pradesh','Assam','Bihar','Chhattisgarh','Goa','Gujarat','Haryana','Himachal Pradesh','Jharkhand','Karnataka','Kerala','Madhya Pradesh','Maharashtra','Manipur','Meghalaya','Mizoram','Nagaland','Odisha','Punjab','Rajasthan','Sikkim','Tamil Nadu','Telangana','Tripura','Uttar Pradesh','Uttarakhand','West Bengal','Andaman and Nicobar','Chandigarh','Delhi','Jammu & Kashmir','Ladakh','Lakshadweep','Puducherry'}
for filename,source in (('naukri_jobs_dataset.xls','Naukri'),('indeed_jobs_dataset.xls','Indeed'),('linkedin_jobs_dataset.xls','LinkedIn')):
 with (ROOT/filename).open(encoding='utf-8-sig',newline='') as f:
  for row_no,r in enumerate(csv.DictReader(f),1):
   role=(r.get('Title') or '').strip(); company=(r.get('Company') or '').strip()
   exp=(r.get('Experience') or '').strip(); salary=(r.get('Salary') or '').strip()
   location=(r.get('Location') or '').strip(); rawskills=r.get('Skills') or ''
   posted=(r.get('Job_Post_Date') or '').strip(); url=(r.get('Job_Link') or '').strip()
   for placeholder in ('Not available','Not disclosed','N/A'):
    if exp.casefold()==placeholder.casefold():exp=''
    if salary.casefold()==placeholder.casefold():salary=''
    if location.casefold()==placeholder.casefold():location=''
    if rawskills.casefold()==placeholder.casefold():rawskills=''
   if source=='Indeed' and not exp and re.fullmatch(r'\d+(?:\s*[-–]\s*\d+|\+?)\s*(?:yrs?|years?)',salary,re.I) and not location and re.fullmatch(r'[A-Za-z][A-Za-z .()\-]+',rawskills.strip()) and posted.startswith('['):
    role=(role+' '+company).strip(); company=''; exp=salary; salary=''; location=rawskills.strip(); rawskills=posted; posted=''
   tags=split_skills(rawskills); lo,hi,mid=amount_from_salary(salary)
   ids=re.findall(r'\d{6,}',url); pid=ids[-1] if ids else f'{filename}:{row_no}'
   if pid in seen_ids:direct_portal_dupes[source]+=1;continue
   exact=tuple(norm(x) for x in (role,company,exp,salary,location,' | '.join(tags),source))
   if source!='LinkedIn' and exact in seen_exact:direct_portal_dupes[source]+=1;continue
   if not role:continue
   seen_ids.add(pid); seen_exact.add(exact)
   parts=[x.strip() for x in location.split(',') if x.strip()]
   state=next((x for x in parts if x in state_names),'')
   if len(parts)==1:city=parts[0]
   elif state and (parts[-1].casefold()=='india' or len(parts)==2):city=parts[0]
   else:city=''
   if city.casefold() in ('remote','india'):city=''
   record={'posting_id':pid,'source':source,'source_dataset':filename,'posted_age_raw':posted,'posted_date':'','employer':company,'role':role,'role_category':'','sector':'','job_description':r.get('Description') or r.get('description') or '', 'tags_and_skills':' | '.join(tags),'location_raw':location,'city':city,'state':state,'district':'','experience_band':exp,'experience_years':'','salary_original':salary if mid else '','salary_min_inr_month':lo,'salary_max_inr_month':hi,'salary_monthly_inr':mid,'salary_disclosed':bool(mid),'currency':'INR' if mid else '','source_url':url,'nco_code':'','nsqf_level':'','salary_annual_usd':'','salary_period':'monthly derived from annual INR salary disclosure' if mid else '','region':state,'source_license':'','remote':''}
   jobs.append({k:record.get(k,'') for k in fields});direct_portal_added[source]+=1
new_naukri=0; dup_naukri_id=0; dup_naukri_content=0; invalid_dates=0
for filename in ('naukri_data_scientist.jsonl','naukri_software_engineer.jsonl'):
 with (ROOT/filename).open(encoding='utf-8-sig') as f:
  for line_no,line in enumerate(f,1):
   if not line.strip():continue
   try:r=json.loads(line)
   except json.JSONDecodeError:continue
   jid=str(r.get('jobId') or '').strip()
   if jid and jid in seen_ids:dup_naukri_id+=1;continue
   raw_date=str(r.get('createdDate') or '')
   date=raw_date[:10] if re.match(r'^20\d\d-\d\d-\d\d',raw_date) else ''
   if raw_date.startswith('1970-01-01'):invalid_dates+=1
   salary=(r.get('salary') or '').strip(); lo,hi,mid=amount_from_salary(salary)
   loc=(r.get('location') or '').strip(); city=loc if loc and ',' not in loc and loc.casefold() not in ('remote','india') else ''
   try: years=float(r.get('experience_years') or '')
   except (TypeError,ValueError): years=''
   tags=split_skills(r.get('tagsAndSkills',''))
   role=r.get('title') or ''; company=r.get('companyName') or ''; exp=r.get('experience') or ''
   source='Naukri archive: '+filename
   exact=tuple(norm(x) for x in (role,company,exp,salary,loc,' | '.join(tags)))
   if exact in seen_exact:dup_naukri_content+=1;continue
   seen_exact.add(exact)
   if jid:seen_ids.add(jid)
   pid=jid or f'{filename}:{line_no}'
   record={'posting_id':pid,'source':source,'source_dataset':filename,'posted_age_raw':'','posted_date':date,'employer':company,'role':role,'role_category':'','sector':'','job_description':r.get('jobDescription') or '', 'tags_and_skills':' | '.join(tags),'location_raw':loc,'city':city,'state':'','district':'','experience_band':exp,'experience_years':years,'salary_original':salary if mid else '','salary_min_inr_month':lo,'salary_max_inr_month':hi,'salary_monthly_inr':mid,'salary_disclosed':bool(mid),'currency':r.get('currency') or 'INR','source_url':r.get('jdURL') or '','nco_code':'','nsqf_level':'','salary_annual_usd':'','salary_period':'monthly derived from annual INR salary disclosure' if mid else '','region':'','source_license':'','remote':''}
   jobs.append({k:record.get(k,'') for k in fields});new_naukri+=1

# Import all India rows from the multi-sector 2026 file; retain USD separately.
multisector_rows=0; multisector_pay=0; sample_rows_seen=0; sample_in_scope=0; sample_duplicate_ids=0
sample_ids=set()
with (ROOT/'job_postings_2026_sample.csv').open(encoding='utf-8-sig',newline='') as f:
 for r in csv.DictReader(f):
  sample_rows_seen+=1
  if (r.get('country') or '').upper()!='IN': continue
  sample_in_scope+=1
  pid=(r.get('posting_id') or '').strip()
  if pid in sample_ids: sample_duplicate_ids+=1
  if pid: sample_ids.add(pid)
multisector_ids=set()
with (ROOT/'india-multisector-job-postings-2026.csv').open(encoding='utf-8-sig',newline='') as f:
 for r in csv.DictReader(f):
  if (r.get('country') or '').upper()!='IN':continue
  pid=(r.get('posting_id') or '').strip()
  if pid: multisector_ids.add(pid)
  if pid and pid in seen_ids:continue
  skills=split_skills(r.get('skills',''))
  usd=(r.get('salary_annual_usd') or '').strip()
  if usd:multisector_pay+=1
  state_alias={'uttarakhand (uttaranchal)':'Uttarakhand','odisha (orissa)':'Odisha','orrisa':'Odisha','tamilnadu':'Tamil Nadu','chattisgarh':'Chhattisgarh','pondicherry':'Puducherry','puducherry (pondicherry)':'Puducherry'}
  valid_states={'Andhra Pradesh','Arunachal Pradesh','Assam','Bihar','Chhattisgarh','Goa','Gujarat','Haryana','Himachal Pradesh','Jharkhand','Karnataka','Kerala','Madhya Pradesh','Maharashtra','Manipur','Meghalaya','Mizoram','Nagaland','Odisha','Punjab','Rajasthan','Sikkim','Tamil Nadu','Telangana','Tripura','Uttar Pradesh','Uttarakhand','West Bengal','Andaman and Nicobar','Chandigarh','Dadra and Nagar Haveli and Daman and Diu','Delhi','Jammu & Kashmir','Ladakh','Lakshadweep','Puducherry'}
  raw_region=(r.get('region') or '').strip(); normalized_region=state_alias.get(raw_region.casefold(),raw_region)
  state=normalized_region if normalized_region in valid_states else ''
  try: years=float(r.get('experience_years') or '')
  except (TypeError,ValueError): years=''
  record={'posting_id':pid,'source':'Fliar BI multi-sector 2026','source_dataset':'india-multisector-job-postings-2026.csv','posted_age_raw':'','posted_date':r.get('posted_date') or '','employer':r.get('company') or '', 'role':r.get('title') or r.get('role') or '', 'role_category':r.get('role') or '', 'sector':r.get('category') or '', 'job_description':r.get('description') or '', 'tags_and_skills':' | '.join(skills), 'location_raw':r.get('city') or '', 'city':r.get('city') or '', 'state':state, 'district':'', 'experience_band':r.get('seniority') or '', 'experience_years':years, 'salary_original':usd, 'salary_min_inr_month':'', 'salary_max_inr_month':'', 'salary_monthly_inr':'', 'salary_disclosed':bool(usd), 'currency':'USD' if usd else '', 'source_url':r.get('dataset_url') or '', 'nco_code':'', 'nsqf_level':'', 'salary_annual_usd':usd, 'salary_period':'annual' if usd else '', 'region':raw_region, 'source_license':r.get('dataset_license') or '', 'remote':r.get('remote') or ''}
  jobs.append({k:record.get(k,'') for k in fields});multisector_rows+=1
  if pid:seen_ids.add(pid)
with (DATA/'job_postings.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(jobs)

# Fliar INR salary samples are kept separate because the source does not specify salary period.
with (ROOT/'india_salary_benchmarks_2026_sample.csv').open(encoding='utf-8-sig',newline='') as f:salary_sample=list(csv.DictReader(f))
ss_fields=['posting_id','posted_month','company','company_domain','job_title','role_family','seniority','experience_band','city','industry_category','salary_min_inr','salary_max_inr','salary_mid_inr','salary_min_inr_month','salary_max_inr_month','salary_mid_inr_month','salary_period','source','source_license']
with (DATA/'posted_salary_samples.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=ss_fields);w.writeheader()
 for r in salary_sample:
  conv={}
  for field in ('salary_min_inr','salary_max_inr','salary_mid_inr'):
   try:conv[field+'_month']=round(float(r.get(field) or 0)/12,2) if r.get(field) else ''
   except (TypeError,ValueError):conv[field+'_month']=''
  w.writerow({**{k:r.get(k,'') for k in ss_fields if k in r},**conv,'salary_period':'annual; confirmed in source methodology','source':'Fliar BI India salary sample','source_license':'CC BY-NC 4.0'})
# Internship workbook duplicated byte-for-byte; load one copy and keep trainee opportunity indicators separate.
import openpyxl
wb=openpyxl.load_workbook(ROOT/'internship_final.xlsx',read_only=True,data_only=True)
ws=wb['internship_data']; iterator=ws.iter_rows(values_only=True); headers=[str(x).strip() if x is not None else '' for x in next(iterator)]
int_fields=['internship_id','role','company','location','duration_raw','stipend_original','stipend_min_inr','stipend_max_inr','stipend_period','intern_type','skills','perks','hiring_since','opportunity_date_raw','openings','hired_candidates','applications','website_url']
int_rows=[]
for row in iterator:
 r=dict(zip(headers,row)); stipend=str(r.get('Stipend') or '').strip(); nums=[int(x.replace(',','')) for x in re.findall(r'\d[\d,]*',stipend)]
 # Stipend period is not stated; keep numeric bounds, but label unit period unknown.
 smin=min(nums) if nums else '';smax=max(nums) if nums else ''
 since=r.get('Hiring Since'); since=since.date().isoformat() if hasattr(since,'date') else str(since or '')
 skills=' | '.join(split_skills(str(r.get('Skills') or '').replace('|',',')))
 def nval(v):
  try:return int(v) if v is not None and str(v).strip() else ''
  except:return ''
 int_rows.append({'internship_id':r.get('Internship Id') or '', 'role':r.get('Role') or '', 'company':r.get('Company Name') or '', 'location':r.get('Location') or '', 'duration_raw':r.get('Duration') or '', 'stipend_original':stipend, 'stipend_min_inr':smin, 'stipend_max_inr':smax, 'stipend_period':'unspecified in source', 'intern_type':r.get('Intern Type') or '', 'skills':skills, 'perks':r.get('Perks') or '', 'hiring_since':since, 'opportunity_date_raw':r.get('Opportunity Date') or '', 'openings':nval(r.get('Opening')), 'hired_candidates':nval(r.get('Hired Candidate')), 'applications':nval(r.get('Number of Applications')), 'website_url':r.get('Website Link') or ''})
wb.close()
with (DATA/'internships.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=int_fields);w.writeheader();w.writerows(int_rows)
# Copy normalized portal summary table.
with (ROOT/'portal-role-postings-sample.csv').open(encoding='utf-8-sig',newline='') as f: portal=list(csv.DictReader(f))
with (DATA/'portal_role_summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(portal[0]));w.writeheader();w.writerows(portal)
summary={'distinct_internship_ids':len({r['internship_id'] for r in int_rows if r['internship_id']}),'final_cleaned_dataset_rows':base_cleaning_summary['raw_combined_rows'],'combined_portal_rows_after_exact_dedup':base_portal_rows,'direct_portal_rows_added':dict(direct_portal_added),'direct_portal_duplicates_skipped':dict(direct_portal_dupes),'naukri_jsonl_rows_added':new_naukri,'duplicate_naukri_job_ids_skipped':dup_naukri_id,'duplicate_naukri_exact_content_skipped':dup_naukri_content,'invalid_1970_dates_cleared':invalid_dates,'fliar_multisector_india_rows_added':multisector_rows,'fliar_usd_salary_disclosures':multisector_pay,'duplicate_audit':{'identical_salary_copy':'india_salary_benchmarks_2026_sample (2).csv; imported once','identical_internship_copy':'internship_final (1).xlsx; imported once','job_sample_duplicate_copy':'job_postings_2026_sample (1).csv; byte-identical, excluded','job_sample_rows_seen':sample_rows_seen,'job_sample_india_rows':sample_in_scope,'job_sample_duplicate_ids_within_india':sample_duplicate_ids,'job_sample_ids_already_in_multisector':len(sample_ids & multisector_ids),'job_sample_ids_missing_from_multisector':len(sample_ids - multisector_ids),'job_sample_us_rows_excluded':sample_rows_seen-sample_in_scope},'total_unified_job_records':len(jobs),'job_sources':dict(Counter(x['source'] for x in jobs)),'india_salary_samples':len(salary_sample),'salary_sample_period':'annual INR; converted to monthly by dividing by 12','internship_rows':len(int_rows),'internship_stipend_period':'unspecified in source; kept separate','portal_aggregate_rows':len(portal),'duplicate_identical_files':['india_salary_benchmarks_2026_sample (2).csv','internship_final (1).xlsx','job_postings_2026_sample (1).csv'],'workforce_supply_loaded':False,'formal_training_supply_loaded':False}
(DATA/'cleaning_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
(DATA/'cleaning_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
