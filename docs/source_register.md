# Source register

| Source | Imported use | Coverage / caveat |
|---|---|---|
| `final_cleaned_dataset.xls` (CSV text) | Combined Naukri / Indeed postings, de-duplicated; partial LinkedIn portion excluded | Relative dates, no cross-platform vacancy matching |
| `naukri_jobs_dataset.xls`, `indeed_jobs_dataset.xls`, `linkedin_jobs_dataset.xls` (CSV text) | Raw source portal postings and IDs | Duplicates removed by source IDs or exact normalized content; dates mostly relative |
| `naukri_data_scientist.jsonl` | Historical India data-science demand and explicit advertised INR pay | Targeted archive, date span 2015–2024; duplicate IDs removed |
| `naukri_software_engineer.jsonl` | Historical India software demand and explicit advertised INR pay | Targeted archive, date span 2015–2024; duplicate IDs removed |
| `india-multisector-job-postings-2026.csv` (Fliar BI) | India sector, role, state/city and demand | 19,994 rows, Jan–Jun 2026; CC BY-NC 4.0; some salary in annual USD |
| `job_postings_2026_sample.csv` (+ identical `(1)` copy) | Duplicate/scope audit only | 80,015 US rows excluded; all 19,994 India IDs already exist in Fliar file |
| `WEF_Future_of_Jobs_Report_2025.pdf` | External directional evidence for future role outlook | Employer expectations through 2030; global and India insight sections, not India vacancy counts |
| `skills-demand-india.csv` (Jobspiq) | 30-day technology skill-demand benchmark | 76 skills; as of 18 Oct 2026; overlapping counts/shares |
| `tech-salaries-stated-india.csv` (Jobspiq) | Salary quartiles by experience, role family and skill | 504 disclosed salaries, 90-day window; source reports LPA |
| `india_salary_benchmarks_2026_sample.csv` (Fliar BI) | Role/city salary sample | 12,958-row fixed company sample, Jan 2024–Jun 2026; annual INR; CC BY-NC 4.0 |
| `internship_final.xlsx` | Internship opportunities, application counts and stipend text | 6,642 rows; stipend period unspecified; not formal worker supply |
| `portal-role-postings-sample.csv` | Historical portal/category aggregate validation | Aggregate counts only; not added to row-level totals |
| PLFS, MoSPI | Needed for broad employed-worker and earnings supply | Not present in workspace |
| PMKVY, NAPS, Sector Skill Council data | Needed for training/certification pipeline | Not present in workspace |
| NCO / NSQF classifications | Occupation and qualification normalization | No verified code mapping loaded |

