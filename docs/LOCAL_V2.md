# Local SkillBridge setup

Use the development branch with Python 3.12, Node 22, npm, curl and Poppler's pdftotext on PATH. The downloaded source tree excludes the private archive, generated tables, account database and local indexes. Work in a private directory. The supplied Fliar extracts carry CC BY-NC terms. Several portal extracts have unknown redistribution rights. Keep them and the resulting index local.

## Prepare the evidence

Run these commands from the project root after activating a Python virtual environment.

```sh
python -m pip install -r requirements.txt -r requirements-index.txt -r requirements-analysis.txt httpx
python -m app.prepare "/path/to/article.zip" --official --analysis
python -m unittest discover -s tests -v
python -m app.evaluate_guidance
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal run the following commands. Open http://localhost:5173 and select My account or AI Career Guidance.

```sh
cd frontend
npm ci
npm run build
npm run dev
```

The archive argument accepts a local path and extracts only top-level data files. It skips identical existing files and stops on conflicting content. Do not unpack the archive over the repository. On subsequent runs start the two servers directly. Stop the API before replacing source data or rebuilding the index.

Omit --official for an archive-only build. The official import downloads and caches public PDFs in data/private. It requires curl and pdftotext. Omit --analysis to skip the historical salary check and Power BI exports. These switches do not remove previously imported files.

## Update and verify

- Run `python -m app.official` for DGE NCO 2015, DGT COPA and sewing curricula, PLFS and the PMKVY annexure. Existing cached documents are reused. The importer checks the national WPR and each annual training total against the selected editions. Inspect publisher revisions before changing validation constants.
- Run `python -m app.trades` for the [DGT CTS register](https://dgt.gov.in/en/cts-details). It preserves trade, sector, eligibility, duration, approval year, qualification level, batch text and syllabus link separately. A batch size does not establish seat availability.
- Run `python -m app.index_careers` after changing documents or cleaned data. The index uses FTS5 and 384-dimensional word vectors estimated from co-occurrence in posting titles and skill contexts. Ranking requires matching terms, so paraphrases can miss. PDF citations use physical page numbers. Text is untrusted and displayed as escaped excerpts. The assistant does not run commands from retrieved content or send prompts to an external service.
- Inspect data/source_manifest.json, data/official.json, data/trades.json and data/career_manifest.json for provenance. Reviewing the supplied archive produced 118,644 mixed-period postings, 12,958 separate advertised-pay records and 6,642 internships. The internship workbook contains 6,555 distinct external IDs. Repeated IDs retain separate index row identifiers. The index held 176,681 chunks, including 517 from NCO, 91 from COPA, 64 from sewing, 693 from nine other DGT curricula, one NCVET summary and 1,096 from the World Economic Forum report.
- The [PLFS 2023–24 report](https://mospi.gov.in/sites/default/files/publication_reports/AnnualReport_PLFS2023-24L2.pdf#page=130) Table 17 supplies 36 state/UT estimates and one national estimate for the age 15+ worker population ratio. [PMKVY Annexure II(a)](https://www.msde.gov.in/static/uploads/2026/02/ea9aeb01c84a5bfe4b5d18ae591224a0.pdf#page=4) yielded 3,463 district-year counts for 2020–21 through 2024–25. Dashes are omitted. These sources cannot support an occupational shortage estimate.
- The city map uses approximate centres and a public-domain [Natural Earth land layer](https://www.naturalearthdata.com/downloads/110m-physical-vectors/). City totals require a city tag. Explorer filters also match location text, including multi-city postings.
- The salary validation uses the latest fifth of months as a holdout. It is separate from the observed INR quartiles and does not predict future salaries. Demand forecasts remain unavailable without a comparable historical panel.

## Accounts and planning

Use `python -m app.auth` in the same working directory as the API to create one administrator with a fresh address and a password of at least 12 characters. An existing account cannot be elevated by that command. Registration creates students. Administrators change roles in My account and cannot change their own role. A change invalidates the affected sessions. Bearer sessions expire after one hour. AUTH_DB_PATH can select another private SQLite database for both processes.

Public dashboards remain open. Government and institution users can save personal notes in their matching portal. Admin users can use both, but each note is private to its owner. This setup is for local development. Keep the API on loopback and protect the database and backups.

## Optional PostgreSQL

The default local index works without Docker. To mirror the index into a dedicated database, set a private POSTGRES_PASSWORD in .env for Compose, then set DATABASE_URL in the API and importer shell to the corresponding PostgreSQL connection string. Never commit either value.

```sh
docker compose up -d --wait database
python -m pip install -r requirements-db.txt
python -m app.evidence_retrieval
```

Compose initializes database/001_evidence.sql on a fresh volume. Apply that migration with psql on an existing dedicated database before import. The importer replaces only career-ppmi-v1 chunks in one transaction. With DATABASE_URL configured, PostgreSQL cosine distance reorders locally retrieved candidates. Keep the local index. Rebuild both together. Unset DATABASE_URL to return to local-only mode.

## Refreshing an existing official index

Stop the local API. In the activated environment with the index dependencies installed, run the following from a checkout that already has the official trade catalogue, SQLite index and career manifest.

```sh
python -m app.additional_sources
python -m app.evaluate_guidance
```

The refresh replaces the supplementary records and reuses cached downloads. A fresh import with `--official` includes them automatically. For a full rebuild of distributional features after a refresh, run `python -m app.index_careers`. Repeat the pgvector import if using that mirror. Restart Windows with `.\start-local.ps1` without flags. Keep the cache, indexes and generated files private.

The full-archive evaluation checks 13 source matches, including course page references and a qualification ID. It independently reconciles title matches for Data Analyst in Hyderabad against 166 posting IDs and 14 INR disclosures in this snapshot. An exact title filter has a narrower scope. The evaluation also checks missing evidence, clarification, time allocation and regional totals. These checks measure retrieval and answer grounding, not model training.

### Source coverage and limitations

- The [DGT catalogue](https://dgt.gov.in/en/cts-details) contains 170 entries in this snapshot. Eleven curricula supply 848 indexed excerpts. Seven of the nine additional PDFs yielded 108 structured outcomes. Smart City IoT and Electrician use different tables and remain searchable as page text. Inspect `data/supplement.json` for individual URLs, page references and checksums.
- [NQR](https://nqr.gov.in/) directs users to KaushalVerse. Search the [NCVET register](https://kaushalverse.ncvet.gov.in/homepage/qualification-details?id=1CSSbH4c2izLLxpygSrMHw%3D%3D) for QG-4.5-IT-05318-2026-V1-NIELIT. The local factual summary covers this single NSQF 4.5 qualification. Legacy PDF links returned HTTP 503 and the rendered register exposed no stable bulk file. To update, verify the approval dates, eligibility, credits and eight module durations against the record before editing AI in app/additional_sources.py. The importer checks their 540-hour sum.
- MoSPI PLFS [2025 table 17.0](https://www.mospi.gov.in/uploads/publications_reports/publications_reports1780040415321_0624fb13-fb47-40bc-b470-7c7e9635c3ef_PLFS_2025_F_REV_29052026.pdf#page=149) supplies 37 worker-population ratios including India at 57.4% under usual status. [July–September 2026 table 3](https://mospi.gov.in/uploads/publications_reports/publications_reports1794297172776_05eae330-7f2d-45ec-84c5-07031201ecf1_PLFS_QB_July-Sept_2026_m.pdf#page=28) supplies 23 including India at 52.7% under current weekly status. Both cover age 15+. Different definitions preclude a direct trend.
- The [PIB PMKVY tables](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2297203&lang=2&reg=3) cover 140 state-year and 144 sector-year observations from FY 2023–24 through 30 June 2026. These are overlapping breakdowns. Keep FY 2026–27 partial. The published FY 2024–25 trainee total exceeds the listed state sum by 120. The app flags the difference without allocating it. Neither training nor population ratios measure available workers by role.
