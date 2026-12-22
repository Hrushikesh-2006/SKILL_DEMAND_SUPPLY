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
- Inspect data/source_manifest.json, data/official.json, data/trades.json and data/career_manifest.json for provenance. Reviewing the supplied archive produced 118,644 mixed-period postings, 12,958 separate advertised-pay records and 6,642 internships. The internship workbook contains 6,555 distinct external IDs. Repeated IDs retain separate index row identifiers. The index held 175,987 chunks, including 517 from NCO, 91 from COPA, 64 from sewing and 1,096 from the World Economic Forum report.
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
