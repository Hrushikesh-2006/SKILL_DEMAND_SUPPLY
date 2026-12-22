# India Skill Demand–Supply and Pay Analysis

## Objective
Map India-wide workforce supply against employer demand, identify shortages and surpluses by skill, sector, state/city and experience, and show the compensation associated with each skill. Hyderabad is one location in the national comparison, not the study boundary.

## Scope and unit of analysis
- Geography: India, with state/UT and city cuts where source coverage supports them.
- Period: latest available year, plus a 3–5 year trend where comparable data exists.
- Segments: AI/data, software/cloud/cybersecurity, healthcare, manufacturing/electronics, construction, logistics, finance/business, and other major sectors indicated by the source data.
- Record unit: job posting or employed worker, with source, date, geography, occupation/role, normalized skill, experience, education, employment type, and salary fields retained.
- Separate formal online hiring from the wider workforce; do not treat posting counts as total vacancies or training completions as job-ready workers.

## Questions to answer
1. Which skills and roles have the most advertised demand nationally, and how is that changing?
2. What is the available supply of workers with those skills, and how well do training/certification pipelines align?
3. Where are demand and supply mismatched by state/city, sector, experience, and education?
4. How much are workers paid for each skill/role? Compare posted salary distributions and observed worker earnings, where available.
5. Which skills show the strongest pay premium after controlling for role, experience, location, and sector?

## Data plan
- Demand: deduplicated job postings with role, skill, location, experience and disclosed salary; document platform coverage and duplicate handling.
- Supply: PLFS worker microdata for employment/earnings and occupation/industry; PMKVY, NAPS and Sector Skill Council training/certification outputs; graduate or professional supply if comparable data can be obtained.
- Pay: posted salary ranges from vacancies plus PLFS earnings by occupation/industry/education; normalize to monthly and annual INR, retain salary period and flag missing/estimated values.
- Context: official skill reports and employer/talent reports used as benchmarks, not pooled into raw counts unless definitions and periods match.

## Measures
- Demand: posting count, share of postings, growth, employer count and location/sector concentration.
- Supply: employed workers with relevant occupation/skill proxies, training completions and certifications, with separate definitions and coverage notes.
- Gap: demand-to-supply proxy or index only when denominators are comparable; otherwise present a transparent mismatch score and label it as a proxy.
- Pay: median and P25–P75 salary by skill/role, experience and location; AI/skill premium estimated against comparable roles when data permits.
- Opportunity: high-demand + low-supply + above-median pay, with confidence/coverage indicators.

## Analysis and visuals
1. National overview: demand, supply indicators, pay distribution, and data coverage.
2. Skill ranking: highest demand, fastest growth, tightest supply proxy, and highest pay.
3. Demand–supply matrix by skill family and sector.
4. India map and state/city comparison, including Hyderabad as a benchmark.
5. Salary comparisons by skill, experience, sector, and location; show ranges and sample sizes.
6. Time trends and training-pipeline alignment.
7. Sensitivity checks for platform coverage, undisclosed salaries, duplicate postings, and incompatible definitions.

## Deliverables
- Reproducible cleaned dataset and source/field dictionary.
- National analysis report with methods, caveats, findings and recommendations.
- Dashboard or presentation with filters for geography, skill, sector and experience.
- Salary tables with INR period clearly labeled and sample counts shown.

## Known benchmark signals to validate against primary data
- India had roughly 230,000 AI-skill vacancies annually in 2021–24 in the World Bank/Lightcast series; this is online posting evidence, not all labor demand.
- A 2024 Deloitte–Nasscom estimate projected AI talent demand rising from 600,000–650,000 to over 1.25 million by 2027.
- PLFS-based 2023–24 analysis reports 88% of workers in low-competency occupations and 10–12% in high-competency roles; five sectors account for over 66% of vocational training.
- These benchmark figures use differing definitions and periods and must not be combined into one gap ratio.

## Current data status / next input
The workspace includes heterogeneous job-market files. The cleaned unified postings table now contains about 119k source records from combined Naukri/Indeed/LinkedIn data, two historical Naukri JSONL corpora, and India-only 2026 multi-sector postings. Separate outputs hold 76-skill demand snapshots, 25 salary benchmark groups, 12,958 salary sample rows, 6,642 internships, and portal-level summaries. See `data/IMPORT_NOTE.md` and `india_skill_demand_supply_analysis.md`.

The project can now describe demand patterns and advertised pay, with source and period caveats. It still lacks PLFS workforce supply and PMKVY/NAPS/Sector Skill Council training records, so no validated demand-supply gap or forecasting model is available yet. NCO/NSQF mapping and district-level workforce data also remain outstanding.
