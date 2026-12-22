# India skill demand and pay: first-pass analysis

## Scope and method

The normalized job-posting table contains **118,644 source records** from several datasets and periods. They are not active vacancies or a census of Indian hiring. Portal data were deduplicated by source IDs where available and exact normalized content where IDs were absent; Naukri archive duplicates were removed by job ID and exact content. No cross-platform vacancy matching was attempted.

Demand, salary, internships, worker supply and training outputs are kept separate. PLFS workforce and formal training data are not present, so this analysis cannot calculate a valid demand–supply gap. Directional role outlook and pay scenarios are shown separately below.

## Source coverage

| Source | Records | Period / limitation |
|---|---:|---|
| Naukri archive: naukri_software_engineer.jsonl | 82,614 | Naukri archive; dates span 2015–2024; targeted software-engineering sample |
| Fliar BI multi-sector 2026 | 19,994 | India-only; 2 Jan–30 Jun 2026; CC BY-NC 4.0 |
| Naukri archive: naukri_data_scientist.jsonl | 13,606 | Naukri archive; dates span 2015–2024; targeted data-science sample |
| Indeed | 1,231 | Raw portal export; mostly relative dates; platform coverage differs |
| Naukri | 1,137 | Raw portal export; mostly relative dates; platform coverage differs |
| LinkedIn | 62 | Raw portal export; mostly relative dates; platform coverage differs |

The Naukri archives include malformed Unix-epoch dates that were blanked. The multi-sector feed includes some annual USD pay values; they remain USD and are excluded from INR summaries.

## Demand signals

### India technology skills snapshot

The separate Jobspiq aggregate reports active-job counts over a 30-day window, as of 18 October 2026. It is not pooled with the job-posting records. Skill shares can overlap because a single job ad can request multiple skills.

| Rank | Skill | Active jobs | Share of tech jobs |
|---:|---|---:|---:|
| 1 | Python | 20,331 | 29.4% |
| 2 | SQL | 14,615 | 21.2% |
| 3 | CI/CD | 13,985 | 20.3% |
| 4 | AWS | 12,923 | 18.7% |
| 5 | Microsoft Azure | 11,930 | 17.3% |
| 6 | Java | 9,846 | 14.3% |
| 7 | REST APIs | 9,456 | 13.7% |
| 8 | JavaScript | 8,096 | 11.7% |
| 9 | DevOps | 7,988 | 11.6% |
| 10 | Google Cloud (GCP) | 7,031 | 10.2% |
| 11 | Kubernetes | 7,000 | 10.1% |
| 12 | Docker | 6,909 | 10% |

Python, SQL, CI/CD, AWS and Microsoft Azure lead this snapshot.

### Skills tagged in the combined postings

These are exploratory counts across mixed source years, platforms, sectors and collection methods; they are not national vacancy totals.

| Skill | Tagged postings |
|---|---:|
| JavaScript | 18,996 |
| Python | 10,855 |
| HTML | 10,838 |
| Development | 10,712 |
| Coding | 9,328 |
| Sql | 9,043 |
| Agile | 8,874 |
| MySQL | 8,567 |
| CSS | 7,916 |
| Front End | 7,546 |
| Git | 7,491 |
| Jquery | 7,426 |
| Debugging | 6,905 |
| Computer Science | 6,763 |
| Automation | 6,662 |

### Geography

The largest single-city record counts are concentrated in major technology hubs. Multi-city source strings are not assigned to a single city. State names are available mainly in the 2026 multi-sector feed; district data are absent.

| City | Postings |
|---|---:|
| Bengaluru | 25,367 |
| Hyderabad | 11,428 |
| Pune | 9,394 |
| Chennai | 7,123 |
| Mumbai | 5,990 |
| Noida | 4,548 |
| Delhi | 3,797 |
| Ahmedabad | 3,473 |
| Gurgaon | 3,306 |
| Kolkata | 1,914 |

Top state/UT values where the source explicitly provides one:

| State / UT | Postings |
|---|---:|
| Karnataka | 3,988 |
| Maharashtra | 2,362 |
| Telangana | 1,747 |
| Tamil Nadu | 1,238 |
| Uttar Pradesh | 1,020 |
| Haryana | 629 |
| Delhi | 524 |
| Gujarat | 446 |
| West Bengal | 254 |
| Rajasthan | 200 |

### Sectors in the 2026 multi-sector source

These counts use the supplied Fliar BI India extract only (Jan–Jun 2026); they do not include all hiring in each sector.

| Sector | Postings |
|---|---:|
| Software & IT | 6,794 |
| Banking & Financial Services | 887 |
| Sales | 636 |
| Healthcare | 459 |
| Marketing | 407 |
| Education & Library | 339 |
| Engineering | 317 |
| Human Resources | 171 |
| Manufacturing | 123 |
| Retail & E-commerce | 112 |
| Data & AI | 112 |
| Aerospace | 103 |

## Pay

### Jobspiq technology pay aggregates

Source salary quartiles are annual LPA. Monthly equivalents divide annual pay by 12; they are not take-home pay. Counts refer to stated salaries. Skill and role groups overlap.

| Segment | Group | Salary n | P25 (LPA) | Median (LPA) | P75 (LPA) | Median/month |
|---|---|---:|---:|---:|---:|---:|
| overall | All tech roles | 504 | 7 | 15 | 26.6 | ₹125,000 |
| experience | 0–1 years | 47 | 3.5 | 5.5 | 9 | ₹45,833 |
| experience | 2–4 years | 180 | 8 | 13 | 20 | ₹108,333 |
| experience | 5–8 years | 151 | 15 | 21.5 | 31.5 | ₹179,167 |
| experience | 9+ years | 34 | 21 | 29.8 | 47.5 | ₹248,333 |
| role_family | Software Development (backend & full-stack) | 146 | 9 | 16 | 28.6 | ₹133,333 |
| role_family | Data Science, ML & AI | 88 | 8 | 18.3 | 30.1 | ₹152,500 |
| role_family | DevOps, SRE & Cloud | 39 | 8.5 | 17.5 | 27.5 | ₹145,833 |
| role_family | QA & Test Automation | 35 | 6.5 | 9 | 12 | ₹75,000 |
| role_family | Data Engineering & Analytics | 32 | 8.5 | 16.5 | 27.4 | ₹137,500 |

Skill salary groups report medians of 16.8 LPA for Python (n=214), 19 LPA for AWS (n=152), 16.3 LPA for SQL (n=142), and 21.8 LPA for Large Language Models (n=72). These do not measure a controlled skill premium: roles, seniority, location and employers are not held constant.

### Naukri archive pay disclosures

| Archive | Postings | Disclosed pay rows | Median posted pay/month |
|---|---:|---:|---:|
| naukri_data_scientist.jsonl | 13,606 | 1,216 | ₹125,000 |
| naukri_software_engineer.jsonl | 82,614 | 4,145 | ₹102,083 |

Advertised annual INR salary ranges are converted to monthly pay using their range midpoint. These are offers, not realized earnings.

### India posted-salary sample

Fliar's sample includes **12,958** salaried postings from Jan 2024–Jun 2026. Its methodology confirms the min/mid/max values are INR per year; monthly values divide annual pay by 12. The sample's overall median is ₹50,000/month. It is a fixed company subset from a 49,355-record salary dataset, so it describes disclosed postings in the sample rather than all workers. [Source methodology](https://fliarbi.com/datasets/india-salary-benchmarks-2026/).

| Role family | Seniority | n | P25/month | Median/month | P75/month |
|---|---|---:|---:|---:|---:|
| software-eng | mid | 1,303 | ₹45,833 | ₹62,500 | ₹110,417 |
| software-eng | senior | 915 | ₹54,167 | ₹87,500 | ₹160,417 |
| sales | manager | 618 | ₹31,250 | ₹45,833 | ₹75,000 |
| other | mid | 531 | ₹33,333 | ₹54,167 | ₹108,333 |
| sales | entry | 430 | ₹20,833 | ₹27,292 | ₹37,500 |
| software-eng | lead | 391 | ₹62,500 | ₹100,000 | ₹187,500 |
| sales | mid | 345 | ₹29,167 | ₹41,667 | ₹62,500 |
| other | entry | 306 | ₹20,833 | ₹27,500 | ₹37,500 |
| other | senior | 298 | ₹58,333 | ₹109,375 | ₹183,333 |
| software-eng | entry | 276 | ₹25,000 | ₹33,333 | ₹50,000 |
| other | manager | 235 | ₹45,833 | ₹81,250 | ₹187,500 |
| customer-service | entry | 209 | ₹18,750 | ₹22,917 | ₹29,167 |

For the largest Data & Analytics seniority group in this sample (mid), median posted pay is ₹87,500/month (n=161).

The multi-sector feed has 1,056 annual USD pay values, kept in USD. The separate Jobspiq snapshot has its own LPA-basis pay quartiles. Do not blend these samples without aligning collection windows, roles and salary bases.

### Internships

The internship workbook has **6,642** records and 6,537 reported application counts (total 464,545; median 28 per record). Reported stipend minima have a median of ₹6,000; the source does not state the stipend period, so values remain unconverted. Applications are interest in internship ads, not workforce supply.

## Future role outlook and salary scenarios

Role tiers combine the current India posting samples and the supplied October 2026 skill snapshot with the World Economic Forum's employer outlook through 2030. They are directional tiers, not national vacancy projections. The separate Fliar salary file is a fixed company subset of advertised annual INR salaries. Its future ranges are nominal scenarios with annual growth bounded from -2% to +8%, not guaranteed earnings.

| Role | Outlook tier | Salary sample n | Observed median / month | 2030 base scenario / month | Scenario range / month |
|---|---|---:|---:|---:|---:|
| Data Engineer / Big Data Specialist | Very high | 152 | ₹115,417 | ₹157,023 | ₹106,457–₹157,023 |
| Cybersecurity / Security Analyst | Very high | 87 | ₹58,333 | ₹79,362 | ₹53,805–₹79,362 |
| AI / Machine Learning Engineer | Very high | 84 | ₹134,375 | ₹182,816 | ₹123,943–₹182,816 |
| Data Analyst / BI Analyst | High | 8,854 | ₹41,667 | ₹56,687 | ₹38,432–₹56,687 |
| Software / Application Developer | High | 3,531 | ₹62,500 | ₹85,031 | ₹57,648–₹85,031 |
| Cloud / DevOps Engineer | High | 138 | ₹87,500 | ₹119,043 | ₹80,707–₹119,043 |
| Data Scientist | High | 74 | ₹62,500 | ₹57,648 | ₹57,648–₹85,031 |
| FinTech / Financial Software Engineer | High | 1 | ₹104,167 | ₹121,860 | ₹96,080–₹141,718 |

Salary model: RandomForestRegressor; train n=10330; later-period holdout n=2591; median absolute error ₹15,554/month; R² 0.483. It predicts advertised salary groupings from role family, seniority, experience, location and industry; metrics are specific to this sample.

The report and API expose a click-through role syllabus and a local TF-IDF retrieval guide. Curriculum modules are suggested learning paths, not accredited syllabi.

## Data quality and next analysis

- The `.xls` files are CSV text; they were parsed accordingly. Identical salary CSV and internship XLSX copies were imported once.
- 108 malformed Indeed rows with a recognizable comma-induced title shift were repaired. Unrecoverable salary strings were cleared rather than guessed.
- Common skill aliases and casing were normalized. Raw source files remain unchanged.
- The 100,009-row job sample copy was excluded; its 80,015 US records were out of India scope, and all 19,994 India IDs match the imported multi-sector India data. Identical salary and internship copies were imported once.
- Fliar multi-sector and salary data are CC BY-NC 4.0; use them with attribution for non-commercial analysis.
- PLFS workforce supply, PMKVY/NAPS/Sector Skill Council training outputs, district data, and verified NCO/NSQF mappings are not in the workspace.
- No valid supply-gap ratio is available until comparable supply and training measures are loaded.

## Reproducibility

Run `py app/clean_all_sources.py`, `py app/build_forecasts.py`, then `py app/analyze_data.py` to rebuild normalized tables, validated model outputs, retrieval corpus and this report. See `data/IMPORT_NOTE.md`, `docs/data_dictionary.md` and `docs/source_register.md`.
