# Data dictionary

CSV outputs use UTF-8 with BOM for spreadsheet compatibility. Source files are not overwritten.

## `job_postings.csv`
One normalized source record per row. Do not interpret the record count as active vacancies.

- `posting_id`, `source`, `source_dataset`: source identifier/provenance.
- `posted_date`, `posted_age_raw`: exact date where source provides one; relative date text retained separately when available.
- `role`, `role_category`, `employer`, `experience_band`: posting descriptors.
- `job_description`: original JD text when supplied by source (currently available in Naukri JSONL archives); blank means the posting source did not provide it.
- `tags_and_skills`: deduplicated, common-alias-normalized tags joined with ` | `.
- `location_raw`, `city`, `state`, `district`, `region`: source location and cautious single-city/state values; blanks mean unknown or ambiguous.
- `salary_original`, `salary_min_inr_month`, `salary_max_inr_month`, `salary_monthly_inr`, `currency`, `salary_period`, `salary_disclosed`: source and normalized pay. Only convert when source period/currency is explicit.
- `salary_annual_usd`: annual USD from Fliar multi-sector data; never combined with INR metrics without a documented exchange rate.
- `source_url`, `source_license`, `nco_code`, `nsqf_level`: provenance and standards mapping fields. NCO/NSQF codes remain blank until verified mappings are made.

## `skill_demand_benchmarks.csv`
Jobspiq aggregate skill demand: `skill`, `active_jobs`, `share_of_tech_jobs_pct`, `as_of`, `window_days`, `source_url`, `attribution`. Shares overlap across skills.

## `salary_benchmarks.csv`
Jobspiq aggregate salary groups: source LPA quartiles and converted `*_inr_month` values, `stated_salaries`, group type, reference date/window, attribution. Monthly values equal annual LPA divided by 12.

## `posted_salary_samples.csv`
Fliar per-record salary sample with role, seniority, city, and INR bounds/midpoint. Fliar methodology confirms source figures are INR/year; the `_inr_month` fields equal annual/12. The 12,958-row file is a fixed company subset of the larger dataset.

## `internships.csv`
Internship listings with role, skills, location, duration, applications, hired-candidate and stipend fields. `stipend_period` is unspecified; internship applicants are not workforce supply.

## Other outputs
- `portal_role_summary.csv`: aggregated historical role/portal totals, not postings.
- `cleaning_summary.json`: import, duplicate and quality counters.
- `analysis_summary.json`: descriptive metrics for the report.

## Interpretation rules
Keep posting observations, active-job aggregates, salary samples, internship data, worker survey estimates, and training completions distinct. Show source period, sample size, location coverage, and salary basis with every result. Use survey weights for PLFS data when added. Do not calculate supply-demand ratios unless the populations, periods and geography are comparable.

