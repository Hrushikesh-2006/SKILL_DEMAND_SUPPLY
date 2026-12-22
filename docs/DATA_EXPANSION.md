# Data expansion and evidence requirements

Uploaded article.zip inventory: 24 files, 265015799 uncompressed bytes. Raw files remain outside Git pending provenance and redistribution review.

Exact duplicate pairs (SHA-256 checked):
- india_salary_benchmarks_2026_sample (2).csv and india_salary_benchmarks_2026_sample.csv
- internship_final (1).xlsx and internship_final.xlsx
- job_postings_2026_sample (1).csv and job_postings_2026_sample.csv

CSV row counts before cross-source deduplication: salary sample 12958; India multisector postings 19994; mixed-country postings 100009; portal role aggregates 22; skills benchmark 76; tech salary aggregates 25. These are not national totals.

## Acquisition targets (not yet downloaded)
- https://www.mospi.gov.in/ — PLFS workforce and earnings, survey weights and occupation codes.
- https://www.data.gov.in/ — licensed government datasets, training and geographic indicators.
- https://www.ncs.gov.in/ — occupational and career references, subject to access and reuse terms.
- https://www.nqr.gov.in/ — verified qualification and NSQF references.
- https://www.skillindiadigital.gov.in/ — training information subject to permitted access.
- https://lgdirectory.gov.in/ — district identifiers and geographic crosswalks.

Keep job postings, salary observations, internships, training completions, and weighted workforce estimates separate. Verify source dates, licenses, geographic identifiers, units and sampling methods before joining. Do not scrape restricted portals or commit raw archives containing personal information.

RAG corpus: retain source URL, document version, page/section, retrieval date, license and chunk identifiers. Require citations and abstain when evidence is missing. WEF report in archive is contextual evidence, not district-level statistics.
