"""Synthetic archive only. Never read or upload private workbooks in CI."""
import io
from zipfile import ZipFile
from openpyxl import Workbook

book=Workbook()
sheet=book.active
sheet.title='internship_data'
sheet.append(['Internship Id','Role','Skills','Number of Applications','Location'])
for identifier in [1,1,2]:
    sheet.append([identifier,'Synthetic Marketing','Communication',3,'Pune'])
buf=io.BytesIO()
book.save(buf)
with ZipFile('fixture.zip','x') as archive:
    archive.writestr('internship_final.xlsx',buf.getvalue())
    archive.writestr('final_cleaned_dataset.xls','Title,Company,Location,Skills,Job_Site_Name\n'+
                     ''.join(f'Synthetic Analyst,Fixture {i},Pune,SQL,Synthetic\n' for i in range(6)))
    archive.writestr('portal-role-postings-sample.csv','role,postings\nSynthetic Analyst,6\n')
    archive.writestr('india_salary_benchmarks_2026_sample.csv','posting_id,job_title,city,salary_mid_inr\nS1,Synthetic Analyst,Pune,120000\n')
    for name in ['naukri_jobs_dataset.xls','linkedin_jobs_dataset.xls','indeed_jobs_dataset.xls',
                 'naukri_data_scientist.jsonl','naukri_software_engineer.jsonl','skills-demand-india.csv',
                 'tech-salaries-stated-india.csv','job_postings_2026_sample.csv','india-multisector-job-postings-2026.csv']:
        archive.writestr(name,'')
