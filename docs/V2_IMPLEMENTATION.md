# Skill Demand Supply V2 — implementation ledger

## Scope
Improve the existing local React/FastAPI application incrementally, preserving the default branch.
A posting is **not** a vacancy census. Training enrolments are **not** necessarily employable worker supply.
Don't publish district-level shortages, national demand totals, or numerical ML forecasts without defensible aligned inputs.

## First change: evidence readiness endpoint
- `GET /api/evidence/readiness` returns input presence for jobs, salaries, internships, worker/training supply, district code mappings, NCO/NSQF mappings, comparable monthly series, and the verified RAG knowledge manifest.
- `present_nonempty` is only a file inventory check; it is never an endorsement of data quality.
- Even with all files present, modules report `inputs_present_unvalidated` until statistical and provenance validation is implemented.
- Tests: `python -m unittest discover -s tests`.

## Next implementation blocks
1. Import manifests and schema validation (license, source URI, dates, geographic codes, dedup audit).
2. Add PostgreSQL migration and ingestion while keeping CSV fallback for existing local development.
3. Produce defensible skill demand/supply comparison only for matched time, place and occupational denominator.
4. Validate dated time series using held-out periods before forecasting; otherwise show insufficient history.
5. Import officially licensed NCO/NSQF documents into source-cited retrieval.
6. Integrate capability states into the React interface, and test API/frontend locally.

## Existing repo limitation
The repository's `data/` folder does not currently contain the CSV records advertised in its README; local data may exist on another machine. The inventory endpoint truthfully reflects what is on the server at runtime.
