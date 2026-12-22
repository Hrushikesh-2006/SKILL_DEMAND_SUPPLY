"""Create tidy Power BI friendly CSV dimensions and fact tables from project outputs."""
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'
outlook=json.loads((DATA/'future_outlook.json').read_text(encoding='utf-8'))
jobs=[]
with (DATA/'job_postings.csv').open(encoding='utf-8-sig',newline='') as f: jobs=list(csv.DictReader(f))

def write(name,rows):
 if not rows:return
 fields=list(dict.fromkeys(k for row in rows for k in row))
 with (DATA/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

write('future_outlook.csv',[{'role_id':r['id'],'role':r['title'],'role_family':r['family'],'outlook_tier':r['outlook'],'sample_postings':r['demand_postings_in_combined_sample'],'salary_sample_n':r['salary_sample_n'],'observed_median_inr_month':r['observed_median_inr_month'],'observed_p25_inr_month':r['observed_p25_inr_month'],'observed_p75_inr_month':r['observed_p75_inr_month'],'projected_2030_base_inr_month':r['projected_2030_base_inr_month'],'projection_low_inr_month':r['projection_low_inr_month'],'projection_high_inr_month':r['projection_high_inr_month'],'projection_assumption':r['projection_assumption']} for r in outlook['roles']])
write('powerbi_company_salary_offers.csv',[{'role_id':r['id'],'role':r['title'],'company':c['company'],'job_title':c['job_title'],'city':c['city'],'sample_size':c['sample_size'],'median_inr_month':c['median_inr_month'],'p25_inr_month':c['p25_inr_month'],'p75_inr_month':c['p75_inr_month'],'source':'Fliar BI fixed company sample; advertised annual INR converted to monthly'} for r in outlook['roles'] for c in r.get('company_offers',[])])

# Count skills once per posting, keeping identifier and source population explicit.
skill_counts={}
for row in jobs:
 for skill in set(x.strip() for x in (row.get('tags_and_skills') or '').split('|') if x.strip()):
  key=(row.get('source',''),skill)
  skill_counts[key]=skill_counts.get(key,0)+1
write('powerbi_skill_demand.csv',[{'source':s,'skill':k,'posting_count':n,'scope':'India mixed period extracts'} for (s,k),n in skill_counts.items()])

sector_counts={}
geo_counts={}
for row in jobs:
 if row.get('source')=='Fliar BI multi-sector 2026' and row.get('sector'):
  sector_counts[row['sector']]=sector_counts.get(row['sector'],0)+1
 if row.get('source')=='Fliar BI multi-sector 2026' and row.get('state'):
  geo_counts[row['state']]=geo_counts.get(row['state'],0)+1
write('powerbi_sector_demand.csv',[{'sector':k,'posting_count':v,'source':'Fliar BI multi-sector 2026'} for k,v in sector_counts.items()])
write('powerbi_geography.csv',[{'state_ut':k,'posting_count':v,'source':'Fliar BI multi-sector 2026'} for k,v in geo_counts.items()])

salary=[]
with (DATA/'posted_salary_samples.csv').open(encoding='utf-8-sig',newline='') as f: salary=list(csv.DictReader(f))
groups={}
for r in salary:
 try: value=float(r['salary_mid_inr_month'])
 except (ValueError,TypeError): continue
 key=(r.get('role_family') or 'Unclassified',r.get('seniority') or 'Unspecified')
 groups.setdefault(key,[]).append(value)
write('powerbi_salary_by_role.csv',[{'role_family':k[0],'seniority':k[1],'salary_sample_n':len(v),'median_advertised_inr_month':sorted(v)[len(v)//2],'p25_inr_month':sorted(v)[int((len(v)-1)*.25)],'p75_inr_month':sorted(v)[int((len(v)-1)*.75)],'period':'monthly equivalent from annual INR advertised salary','source':'Fliar BI fixed company sample'} for k,v in groups.items()])
print('Created Power BI exports: future outlook, company pay, skills, sectors, geography, salary')
