# Imported data and quality notes

The workspace includes CSV, CSV text mislabeled `.xls`, JSONL, XLSX, and aggregate summary files. Original files remain untouched. Rebuild normalized tables with `py app/clean_all_sources.py`, future role/pay outputs and the RAG corpus with `py app/build_forecasts.py`, then refresh the report with `py app/analyze_data.py`.

## Unified job postings

- `final_cleaned_dataset.xls` is CSV text with 3,319 combined portal rows. The Naukri and Indeed rows are cleaned and exact-content duplicates removed. Its partial LinkedIn rows were excluded in favor of the raw export, which has posting IDs.
- The raw Naukri, Indeed and LinkedIn `.xls` files are also CSV text. They were imported after deduplicating by posting IDs where available and exact normalized content for Naukri/Indeed where IDs were absent. Raw LinkedIn duplicate IDs were removed.
- `naukri_data_scientist.jsonl`: 13,691 raw rows. `naukri_software_engineer.jsonl`: 89,966 raw rows. Duplicates across these files and the portal extracts were removed by job ID and exact content. Dates resolved to Unix epoch (1970) were blanked.
- `india-multisector-job-postings-2026.csv`: all 19,994 records have country `IN`, with dates from 2 Jan–30 Jun 2026. Source license is CC BY-NC 4.0. Its 1,056 salaries stay as annual USD and are excluded from INR calculations.
- `job_postings_2026_sample.csv` contains 100,009 records: 80,015 US rows are excluded from this India project; all 19,994 India IDs are already present in the multi-sector file. Its `(1)` copy is byte-identical, so neither copy adds duplicate rows. The audit is in `cleaning_summary.json`.
- Current unified result: **118,644 source records** across the above six source labels. Sources span different years and sampling methods; cross-platform vacancy matching was not attempted. These are not active-vacancy totals.

## Separate data tables

- `skills-demand-india.csv` → `skill_demand_benchmarks.csv`: 76 Jobspiq skills from a 30-day India technology jobs snapshot, as of 18 Oct 2026. Skill counts/shares overlap when ads request multiple skills.
- `tech-salaries-stated-india.csv` → `salary_benchmarks.csv`: 25 Jobspiq salary groups from 504 disclosed salaries over 90 days. Source quartiles are in LPA; monthly INR is annual/12. Groups overlap by role and skill.
- `india_salary_benchmarks_2026_sample.csv` → `posted_salary_samples.csv`: 12,958 Fliar BI India rows, Jan 2024–Jun 2026. Fliar methodology confirms all values are INR per year; monthly pay is annual/12. The sample contains a fixed subset of companies, not the full dataset. The `(2)` file is byte-identical and imported once.
- `internship_final.xlsx` → `internships.csv`: 6,642 rows. Stipend period is unspecified; applications measure interest in these listings, not workforce supply. The `(1)` copy is byte-identical and imported once.
- `portal-role-postings-sample.csv` → `portal_role_summary.csv`: aggregate source/role totals retained separately, not added to row-level totals.

## Cleaning decisions and limits

- Skill tags are split, de-duplicated within each posting, common aliases normalized (for example `NLP` → `Natural Language Processing`, `ML` → `Machine Learning`, and `PowerBI` → `Power BI`), and common casing standardized.
- 108 Indeed rows with a recognizable comma-induced title/column shift were repaired. Invalid strings in salary fields were cleared; no pay values were inferred.
- Explicit Naukri annual INR salary ranges were converted to monthly INR from their range midpoints. LPA aggregate pay was converted from annual/12. USD salary values remain USD. Fliar salary sample annual INR is divided by 12; internship stipend periods remain unknown and unconverted.
- Multi-city location strings remain in `location_raw`; `city` is populated only for a single city or an explicit city/state location. State/district are not inferred from city names. Explicit state names in the Fliar feed were standardized; district data are absent.
- No PLFS worker supply, PMKVY/NAPS/Sector Skill Council training data, or verified NCO/NSQF mappings were found. The project cannot calculate a measured demand–supply gap. Future role tiers combine supplied India evidence with WEF employer outlook, while salary scenarios are bounded nominal assumptions; see `future_outlook.json` for model metrics and limits.
- The earlier 88-row Hugging Face preview is retained in `naukri_first_rows.json` for provenance but is not used in the unified table.

See `cleaning_summary.json` and `analysis_summary.json` for machine-readable counts and indicators.

