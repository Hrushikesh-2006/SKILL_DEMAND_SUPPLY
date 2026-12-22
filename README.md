# AI Skill Demand Supply

Local Indian labour-market intelligence for students comparing roles and planners reviewing observed posting evidence. The student-facing Role Explorer opens first, initially filtered to Hyderabad when matching records exist. Data stay on the local machine.

## First run with the supplied archive

Follow the [setup and evidence guide](docs/LOCAL_V2.md) for the full import, administrator provisioning, local assistant, regional data, tests and optional pgvector setup. Keep article.zip and extracted files private.

## Start on Windows

In PowerShell from this folder, run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\start-local.ps1 -Archive "C:\path\article.zip" -Official -Analysis
```

For an existing import, omit all flags to reuse cached data. For a fresh import, install Python 3.12, Node 22, npm, curl and Poppler (pdftotext) first. The first run creates `.venv`, installs the pinned Python packages and frontend packages, rebuilds normalized CSVs from the supplied files, writes `data/source_manifest.json`, and starts both local services.

- UI: <http://localhost:5173>
- API: <http://localhost:8000/docs>

To restart after the first setup, run `.\start-local.ps1` again. To run in two visible terminals instead:

```powershell
# Terminal 1, project root
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2
Set-Location frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Runtime services bind to localhost and do not need Docker, a GPU, an external account, or a paid API key. `.env.example` documents that no environment variables are required. Local TF-IDF-style retrieval ranks only supplied role guide text. Exact posting and salary metrics are computed from local CSV tables.

## Available screens

- **Role Explorer:** filter roles by location, experience, sector, source, and text; view observed posting and pay counts, supplied skill tags, employers, source-linked records, a guidance roadmap, and a weekly learning plan.
- **Student Skill Navigator:** compare distinct skill mentions and skill-tag denominators across jobs or internships; get within-role study suggestions, skill roadmaps, locally saved progress, role comparisons, practice quizzes, and source-cited career guidance.
- **Overview:** observed posting totals and role counts, with limits on trend comparison.
- **Salary:** disclosed comparable monthly INR for the selected role/location/experience, including quartiles and sample-size caveats. USD and aggregates are not mixed into INR results.
- **Internships:** independent search by role, location, and skill. Stipend amounts retain the source's unspecified period.
- **Training planner:** observed local demand only. It states that training supply is unavailable when records cannot be matched.
- **Data & methods:** source and coverage limits, cleaning behavior, and forecast supportability.

Job posting counts are records in supplied samples, not live openings or a national vacancy estimate. The unified posting sources have inconsistent dates and gaps, so a comparable monthly role series and demand forecast are not supported. No training completions/capacity, PLFS workforce supply, district mapping, or verified NCO/NSQF mapping was supplied. Career steps are suggestions, not official syllabi or certifications.

## Supplied data and ingestion

Original files remain in the project root. Rebuild cleaned outputs and duplicate audits with:

```powershell
.\.venv\Scripts\python.exe app\clean_all_sources.py
.\.venv\Scripts\python.exe app\build_source_manifest.py
```

`data/source_manifest.json` records supplied filenames, source, license where known, date coverage, fields, raw row counts and rows retained after cleaning. `data/cleaning_summary.json` records deduplication and exclusions. Source notes are in [data/IMPORT_NOTE.md](data/IMPORT_NOTE.md), [docs/source_register.md](docs/source_register.md), and [docs/data_dictionary.md](docs/data_dictionary.md).

Last ingestion from the provided files produced:

- **118,644** normalized job records across Naukri, Indeed, LinkedIn, and Fliar India multisector data.
- **12,958** separate Fliar salary sample rows (annual INR converted to monthly for supported comparisons).
- **6,642** separate internship listings (stipend period unspecified).
- Duplicate copies of the salary and internship files were imported once. The 100,009-row job sample contributed no new India records: its 19,994 India IDs already exist in the multisector file, and its 80,015 US rows were excluded.

Input formats include CSV, XLSX, JSONL, PDF, and CSV text stored in several `.xls` files. No input file is overwritten. See the generated source manifest for per-file fields and limitations.

## Configuration and local development

- Python package versions are pinned in `requirements.txt`.
- Frontend dependencies and resolved versions are pinned in `frontend/package-lock.json`.
- Copy `.env.example` only if you need to set the optional Gemini key; local retrieval works without it.
- Logs from the startup script go to `local-logs/`.

Forecast evaluation: the available unified job dates are too incomplete and inconsistent for a comparable monthly time series. The app uses the honest fallback **“Insufficient history to forecast”** and does not display the prior scenario forecast as observed demand or future pay.
