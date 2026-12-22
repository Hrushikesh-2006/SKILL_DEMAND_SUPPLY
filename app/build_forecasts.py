"""Build transparent India role outlooks and validate a salary ML model."""
import csv, json, math, re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import mean_absolute_error, median_absolute_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'
ROLES=[
 {"id":"ai-ml-engineer","title":"AI / Machine Learning Engineer","family":"Data & Analytics","keywords":["machine learning engineer","ai engineer","ml engineer","artificial intelligence","deep learning"],"skills":["Python","Statistics","Machine Learning","SQL","scikit-learn","PyTorch","Model evaluation","APIs","Cloud deployment"],"modules":["Python, Git and data handling","Probability, statistics and linear algebra","SQL and exploratory analysis","Supervised learning and feature engineering","Model evaluation, bias and experiment design","Neural networks with PyTorch","LLM APIs, embeddings and retrieval augmented generation","FastAPI, Docker and cloud deployment","Capstone: deploy and monitor a useful ML service"],"projects":["Train and evaluate a tabular prediction model","Build a document question-answering assistant with citations","Deploy a model API with monitoring and a model card"],"outlook":"Very high","outlook_basis":"WEF India identifies AI and machine learning specialists among fastest-growing roles to 2030; India posting sample and tech skill snapshot provide current demand context."},
 {"id":"data-scientist","title":"Data Scientist","family":"Data & Analytics","keywords":["data scientist","data science","decision scientist"],"skills":["Python","SQL","Statistics","Pandas","Machine Learning","Data visualization","Experiment design","Communication"],"modules":["Python, notebooks and version control","SQL joins, windows and query design","Statistics and probability for decisions","Data cleaning and exploratory analysis","Supervised and unsupervised learning","Experimentation, metrics and causal reasoning","Visualization and stakeholder storytelling","Reproducible pipelines and model deployment","Capstone: solve a business problem end to end"],"projects":["Build a churn or demand prediction with a clear holdout","Design an A/B test analysis","Create a reproducible dashboard and model report"],"outlook":"High","outlook_basis":"Large current data/analytics salary sample and persistent data/AI skills; WEF outlook supports the wider data specialist family."},
 {"id":"data-analyst","title":"Data Analyst / BI Analyst","family":"Data & Analytics","keywords":["data analyst","business intelligence","bi analyst","business analyst"],"skills":["SQL","Microsoft Excel","Power BI","Data cleaning","Statistics","Data visualization","Business communication"],"modules":["Excel formulas, pivots and data quality","SQL filtering, joins and window functions","Data modeling and KPI definitions","Power BI or equivalent dashboarding","Descriptive statistics and sampling","Communicating insights and data ethics","Automated refresh and documentation","Capstone: build a decision-ready business dashboard"],"projects":["Create a SQL-based sales analysis","Publish a Power BI labor-market dashboard","Write a short recommendation from a public dataset"],"outlook":"High","outlook_basis":"Current Indian hiring snapshots show broad analytics and SQL needs; outlook is role-family direction, not a national vacancy count."},
 {"id":"data-engineer","title":"Data Engineer / Big Data Specialist","family":"Data & Analytics","keywords":["data engineer","big data","analytics engineer","data platform"],"skills":["Python","SQL","Data modeling","ETL/ELT","Spark","Airflow","Cloud storage","Docker"],"modules":["Python and advanced SQL","Relational modeling and warehouse design","Batch ETL and data quality checks","Spark and distributed processing concepts","Orchestration with Airflow","Cloud storage and warehouse fundamentals","Streaming concepts and reliable pipelines","Testing, observability and access control","Capstone: build a documented analytics pipeline"],"projects":["Ingest and validate public data into a warehouse","Orchestrate a daily pipeline with tests","Build a small Spark transformation and explain tradeoffs"],"outlook":"Very high","outlook_basis":"WEF India highlights big data specialists among fastest-growing roles to 2030."},
 {"id":"software-developer","title":"Software / Application Developer","family":"Software & IT","keywords":["software engineer","software developer","application developer","backend developer","full stack"],"skills":["JavaScript","Python","Java","Data structures","Git","APIs","SQL","Testing","Cloud fundamentals"],"modules":["Programming foundations and Git","Data structures, algorithms and debugging","HTTP, APIs and web fundamentals","Backend service and database design","Frontend fundamentals and accessibility","Testing, code review and secure coding","Containers and deployment basics","Capstone: deploy a tested full-stack application"],"projects":["Build a role search application backed by a REST API","Add authentication, tests and deployment","Contribute a documented open-source fix"],"outlook":"High","outlook_basis":"Software developers remain a large posting category; WEF global outlook includes application developers in growing roles."},
 {"id":"cybersecurity","title":"Cybersecurity / Security Analyst","family":"Software & IT","keywords":["cyber security","cybersecurity","security analyst","security engineer","information security"],"skills":["Networking","Linux","Identity and access","Security monitoring","Python","Incident response","Cloud security","Threat modeling"],"modules":["Networking, Linux and command line","Security principles and threat modeling","Identity, access control and authentication","Log analysis and security monitoring","Vulnerability management and secure coding","Incident response and evidence handling","Cloud security fundamentals","Governance and responsible practice","Capstone: investigate a simulated defensive incident"],"projects":["Analyze a public security log dataset","Harden a sample cloud application","Write a detection rule and incident report"],"outlook":"Very high","outlook_basis":"WEF India lists security management specialists among fastest-growing roles to 2030."},
 {"id":"cloud-devops","title":"Cloud / DevOps Engineer","family":"Software & IT","keywords":["devops engineer","cloud engineer","site reliability","platform engineer"],"skills":["Linux","Networking","AWS","Microsoft Azure","CI/CD","Docker","Kubernetes","Infrastructure as code","Monitoring"],"modules":["Linux, networking and scripting","Cloud identity, compute and storage basics","Git and CI/CD pipelines","Containers with Docker","Kubernetes concepts and operations","Infrastructure as code","Monitoring, reliability and incident practice","Cloud security and cost basics","Capstone: deploy a monitored service"],"projects":["Build a CI pipeline with automated checks","Deploy a containerized service","Create an infrastructure-as-code environment with alerts"],"outlook":"High","outlook_basis":"India tech skills snapshot records strong cloud and CI/CD demand; future tier is directional."},
 {"id":"fintech-engineer","title":"FinTech / Financial Software Engineer","family":"Finance & Technology","keywords":["fintech engineer","financial software","payments engineer","quantitative developer"],"skills":["Python","SQL","Java","APIs","Data structures","Security","Statistics","Payments concepts"],"modules":["Programming and SQL foundations","Financial products and payment flows","API design and idempotency","Data integrity and transaction concepts","Security, privacy and fraud basics","Testing and observability","Cloud deployment and operational reliability","Capstone: build a safe payment simulation"],"projects":["Create a simulated payment ledger with audit trail","Analyze anonymized transaction patterns","Build a tested financial data API"],"outlook":"High","outlook_basis":"WEF global report identifies FinTech engineers as fast-growing; India-specific count is unavailable."}
]

def loadcsv(name): return pd.read_csv(DATA/name, low_memory=False)
jobs=loadcsv('job_postings.csv').fillna('')
sal=loadcsv('posted_salary_samples.csv')
sal['salary_mid_inr_month']=pd.to_numeric(sal.salary_mid_inr_month,errors='coerce')
sal['posted_month']=pd.to_datetime(sal.posted_month,errors='coerce')
sal=sal[sal.salary_mid_inr_month.between(5000,3000000)].copy()

# Assign role families with explicit keyword rules; one salary row contributes to its first matching family.
def assign_family(row):
 title=str(row.get('job_title','')).casefold(); family=str(row.get('role_family',''))
 for role in ROLES:
  if any(k in title for k in role['keywords']): return role['id']
 if 'data' in family.casefold() and any(k in title for k in ('data scientist','data science','decision scientist')): return 'data-scientist'
 if 'data' in family.casefold() and any(k in title for k in ('data engineer','analytics engineer','big data')): return 'data-engineer'
 if 'data' in family.casefold() and any(k in title for k in ('data analyst','bi analyst','business intelligence analyst')): return 'data-analyst'
 if 'software' in family.casefold(): return 'software-developer'
 return None
sal['role_id']=sal.apply(assign_family,axis=1)
sal['year_month']=sal.posted_month.dt.to_period('M').astype(str)

# Time-based ML validation: train on earlier postings, test on later 2026 postings.
features=['role_family','seniority','experience_band','city','industry_category']
model_summary={'status':'unavailable','model':'RandomForestRegressor','target':'monthly INR advertised salary midpoint','validation':'chronological holdout (latest available six months)'}
valid=sal.dropna(subset=['salary_mid_inr_month','posted_month']).copy()
if len(valid)>200 and valid.posted_month.nunique()>1:
 cutoff=valid.posted_month.quantile(.8)
 train=valid[valid.posted_month<cutoff].copy(); test=valid[valid.posted_month>=cutoff].copy()
 cats=[c for c in features if c in valid]
 train[cats]=train[cats].astype(str); test[cats]=test[cats].astype(str)
 pipe=Pipeline([('prep',ColumnTransformer([('cat',OneHotEncoder(handle_unknown='ignore'),cats)])),('model',RandomForestRegressor(n_estimators=60,min_samples_leaf=5,max_features=.8,n_jobs=1,random_state=42))])
 pipe.fit(train[cats],train.salary_mid_inr_month); pred=np.maximum(0,pipe.predict(test[cats]))
 model_summary.update({'status':'trained','n_train':int(len(train)),'n_test':int(len(test)),'train_end':train.posted_month.max().strftime('%Y-%m'),'test_start':test.posted_month.min().strftime('%Y-%m'),'mae_inr_month':round(float(mean_absolute_error(test.salary_mid_inr_month,pred)),2),'median_absolute_error_inr_month':round(float(median_absolute_error(test.salary_mid_inr_month,pred)),2),'r2':round(float(r2_score(test.salary_mid_inr_month,pred)),3),'note':'Performance applies to this fixed advertised-salary sample; not an earnings guarantee.'})

roles_out=[]
for role in ROLES:
 subset=sal[sal.role_id==role['id']]
 # The median is evidence from current sample. Future values are bounded scenarios, not model certainty.
 n=len(subset); median=float(subset.salary_mid_inr_month.median()) if n else None
 monthly=subset.dropna(subset=['posted_month']).groupby(subset.posted_month.dt.to_period('M'))['salary_mid_inr_month'].median().sort_index()
 trend=None
 if len(monthly)>=8 and monthly.iloc[:4].median()>0 and monthly.iloc[-4:].median()>0:
  trend=float((monthly.iloc[-4:].median()/monthly.iloc[:4].median())**(12/max(1,(monthly.index[-1]-monthly.index[0]).n)) - 1)
 # use conservative bounded future annual nominal growth assumptions and clearly label scenario
 growth= max(-.02,min(.08,trend if trend is not None else .04))
 future=median*((1+growth)**4) if median else None
 demand_count=0
 for _,row in jobs.iterrows():
  title=str(row.get('role','')).casefold()
  if any(k in title for k in role['keywords']): demand_count+=1
 confidence='Low' if n<40 else 'Medium' if n<150 else 'Medium'
 item={k:role[k] for k in ('id','title','family','skills','modules','projects','outlook','outlook_basis')}
 company_offers=[]
 if n:
  company_subset=subset[subset.company.fillna('').astype(str).str.strip().ne('')]
  grouped=company_subset.groupby(['company','job_title','city'],dropna=False)['salary_mid_inr_month'].agg(sample_size='count',median='median',p25=lambda x:x.quantile(.25),p75=lambda x:x.quantile(.75)).reset_index().sort_values(['sample_size','median'],ascending=[False,False])
  company_offers=[{'company':str(x.company),'job_title':str(x.job_title),'city':str(x.city) if pd.notna(x.city) else '', 'sample_size':int(x.sample_size),'median_inr_month':round(float(x.median)),'p25_inr_month':round(float(x.p25)),'p75_inr_month':round(float(x.p75))} for x in grouped.head(12).itertuples(index=False)]
 roadmap=[{'period':'Weeks 1–2','focus':role['modules'][:2],'deliverable':role['projects'][0]}, {'period':'Weeks 3–5','focus':role['modules'][2:4],'deliverable':role['projects'][1] if len(role['projects'])>1 else role['projects'][0]}, {'period':'Weeks 6–8','focus':role['modules'][4:7],'deliverable':'Publish a documented, tested project and explain your design choices.'}, {'period':'Weeks 9–12','focus':role['modules'][7:],'deliverable':role['projects'][-1]}]
 item.update({'salary_sample_n':n,'observed_median_inr_month':round(median) if median else None,'observed_p25_inr_month':round(float(subset.salary_mid_inr_month.quantile(.25))) if n else None,'observed_p75_inr_month':round(float(subset.salary_mid_inr_month.quantile(.75))) if n else None,'projected_2030_base_inr_month':round(future) if future else None,'projection_low_inr_month':round(median*(.98**4)) if median else None,'projection_high_inr_month':round(median*(1.08**4)) if median else None,'projection_assumption':'Nominal scenario from observed role median with annual growth bounded at -2% to +8%; not a causal or guaranteed forecast.','demand_postings_in_combined_sample':demand_count,'salary_confidence':confidence,'company_offers':company_offers,'roadmap':roadmap,'source':'Fliar salary sample Jan 2024–Jun 2026; India posting records; WEF Future of Jobs 2025 India outlook'})
 roles_out.append(item)

forecast={'scope':'India-wide directional role outlook','as_of':'2026-12-18','horizon':'2030','demand_method':'Evidence-ranked role outlook using India posting baseline, supplied October 2026 skill-demand snapshot and WEF India 2025–2030 employer outlook. This does not estimate national vacancy totals.','salary_method':'Random forest advertised-salary regression with time-ordered holdout for model evaluation; future pay shown as bounded nominal scenario around current median, not a direct 2030 model prediction.','salary_model':model_summary,'roles':roles_out,'limitations':['Sources are mixed by period, platform and collection method.','The Fliar pay file is a fixed company subset and advertised compensation, not realized wages.','WEF is employer expectations through 2030 and includes global evidence; India role-specific vacancies are not supplied.','No PLFS worker supply or formal training completions are present, so this is not a demand–supply gap forecast.']}
(DATA/'future_outlook.json').write_text(json.dumps(forecast,indent=2,ensure_ascii=False),encoding='utf-8')

# RAG corpus: short, source-tagged career documents, retrieved locally at runtime via TF-IDF.
docs=[]
for role in roles_out:
 txt=f"{role['title']} India career guide. Demand outlook: {role['outlook']}. {role['outlook_basis']} Skills: {', '.join(role['skills'])}. Syllabus: {'; '.join(role['modules'])}. Projects: {'; '.join(role['projects'])}. Observed advertised salary median {role['observed_median_inr_month']} INR monthly from sample n={role['salary_sample_n']}; scenario 2030 range {role['projection_low_inr_month']} to {role['projection_high_inr_month']} INR/month."
 docs.append({'doc_id':role['id'],'title':role['title'],'text':txt,'source':'India role catalog + provided job and salary datasets + WEF Future of Jobs 2025','source_url':'https://www.weforum.org/publications/the-future-of-jobs-report-2025/5-region-economy-and-industry-insights'})
(DATA/'career_knowledge.json').write_text(json.dumps(docs,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({'salary_model':model_summary,'roles':len(roles_out),'salary_rows':len(sal)},indent=2))
