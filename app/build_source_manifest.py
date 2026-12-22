"""Inspect supplied sources and write a repeatable, local source manifest."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "source_manifest.json"
SOURCES = {
    "final_cleaned_dataset.xls": ("Combined Naukri / Indeed / partial LinkedIn", "Unknown", "Historical portal extract; CSV text mislabeled .xls; partial LinkedIn rows not used in final import."),
    "naukri_jobs_dataset.xls": ("Naukri", "Unknown", "Historical portal extract; CSV text mislabeled .xls; relative posting dates."),
    "indeed_jobs_dataset.xls": ("Indeed", "Unknown", "Historical portal extract; CSV text mislabeled .xls; some malformed rows repaired."),
    "linkedin_jobs_dataset.xls": ("LinkedIn", "Unknown", "Historical portal extract; CSV text mislabeled .xls."),
    "naukri_data_scientist.jsonl": ("Naukri archive", "Unknown", "Targeted data-science archive; not representative of all roles."),
    "naukri_software_engineer.jsonl": ("Naukri archive", "Unknown", "Targeted software-engineering archive; not representative of all roles."),
    "india-multisector-job-postings-2026.csv": ("Fliar BI", "CC BY-NC 4.0", "India rows, 2 Jan–30 Jun 2026; source sample; salary disclosure is annual USD and remains separate."),
    "job_postings_2026_sample.csv": ("Fliar BI sample audit", "CC BY-NC 4.0", "100,009 rows include 80,015 US postings; India IDs duplicate the multisector source; audit only."),
    "job_postings_2026_sample (1).csv": ("Fliar BI duplicate copy", "CC BY-NC 4.0", "Byte-identical to job_postings_2026_sample.csv; excluded from import."),
    "india_salary_benchmarks_2026_sample.csv": ("Fliar BI salary sample", "CC BY-NC 4.0", "Fixed company subset, Jan 2024–Jun 2026; annual INR converted to monthly."),
    "india_salary_benchmarks_2026_sample (2).csv": ("Fliar BI duplicate copy", "CC BY-NC 4.0", "Byte-identical to salary sample; imported once."),
    "skills-demand-india.csv": ("Jobspiq", "Unknown", "76 technology skill aggregates, 30-day snapshot as of 18 Oct 2026; overlapping categories."),
    "tech-salaries-stated-india.csv": ("Jobspiq", "Unknown", "504 disclosed technology salaries over 90 days; source quartiles in LPA."),
    "internship_final.xlsx": ("Internshala", "Unknown", "6,642 internship records; stipend period unspecified."),
    "internship_final (1).xlsx": ("Internshala duplicate copy", "Unknown", "Byte-identical to internship_final.xlsx; imported once."),
    "portal-role-postings-sample.csv": ("Portal role aggregate", "Unknown", "Aggregate rows kept separate; never added to job-level posting totals."),
    "WEF_Future_of_Jobs_Report_2025.pdf": ("World Economic Forum", "See report terms", "Employer expectations through 2030; global report and India section, not observed Indian job postings."),
}
DATE_COVERAGE = {
    "naukri_data_scientist.jsonl": "2015–2024 (invalid 1970 dates cleared)",
    "naukri_software_engineer.jsonl": "2015–2024 (invalid 1970 dates cleared)",
    "india-multisector-job-postings-2026.csv": "2026-01-02–2026-06-30",
    "india_salary_benchmarks_2026_sample.csv": "2024-01–2026-06",
    "skills-demand-india.csv": "30-day snapshot; as of 2026-10-18",
    "tech-salaries-stated-india.csv": "90-day snapshot; reference date 2026-10-18",
    "internship_final.xlsx": "Source opportunity dates; mixed / incomplete",
    "WEF_Future_of_Jobs_Report_2025.pdf": "Employer expectations through 2030",
}

def inspect(path: Path) -> dict:
    source, license_name, limitations = SOURCES[path.name]
    ext = path.suffix.lower()
    item = {"filename": path.name, "source": source, "license": license_name, "date_coverage": DATE_COVERAGE.get(path.name, "Historical / incomplete; see source fields and data notes"),
            "raw_rows": None, "normalized_rows": None, "fields": [], "limitations": limitations}
    if ext in (".csv", ".xls"):
        with path.open("r", encoding="utf-8-sig", newline="", errors="replace") as f:
            reader = csv.DictReader(f)
            item["fields"] = reader.fieldnames or []
            item["raw_rows"] = sum(1 for _ in reader)
        item["format_note"] = "CSV text in .xls extension" if ext == ".xls" else "CSV"
    elif ext == ".jsonl":
        fields = set(); count = 0
        with path.open("r", encoding="utf-8-sig", errors="replace") as f:
            for line in f:
                if not line.strip(): continue
                count += 1
                try: fields.update(json.loads(line).keys())
                except json.JSONDecodeError: pass
        item["raw_rows"] = count; item["fields"] = sorted(fields); item["format_note"] = "JSON Lines"
    elif ext == ".xlsx":
        from openpyxl import load_workbook
        book = load_workbook(path, read_only=True, data_only=True)
        sheet = book[book.sheetnames[0]]
        rows = sheet.iter_rows(values_only=True); headers = [str(v) if v is not None else "" for v in next(rows, [])]
        item["fields"] = headers; item["raw_rows"] = sum(1 for _ in rows); item["format_note"] = f"XLSX, sheet {sheet.title}"
        book.close()
    else:
        item["format_note"] = "PDF reference document"
    source_after = {"naukri_jobs_dataset.xls": cleaning.get("job_sources", {}).get("Naukri"),
                    "indeed_jobs_dataset.xls": cleaning.get("job_sources", {}).get("Indeed"),
                    "linkedin_jobs_dataset.xls": cleaning.get("job_sources", {}).get("LinkedIn"),
                    "naukri_data_scientist.jsonl": cleaning.get("job_sources", {}).get("Naukri archive: naukri_data_scientist.jsonl"),
                    "naukri_software_engineer.jsonl": cleaning.get("job_sources", {}).get("Naukri archive: naukri_software_engineer.jsonl"),
                    "india-multisector-job-postings-2026.csv": cleaning.get("job_sources", {}).get("Fliar BI multi-sector 2026"),
                    "india_salary_benchmarks_2026_sample.csv": cleaning.get("india_salary_samples"),
                    "internship_final.xlsx": cleaning.get("internship_rows"),
                    "portal-role-postings-sample.csv": cleaning.get("portal_aggregate_rows"),
                    "final_cleaned_dataset.xls": cleaning.get("combined_portal_rows_after_exact_dedup"),
                    "india_salary_benchmarks_2026_sample (2).csv": 0,
                    "internship_final (1).xlsx": 0,
                    "job_postings_2026_sample.csv": 0,
                    "job_postings_2026_sample (1).csv": 0,
                    "india_salary_benchmarks_2026_sample.csv": cleaning.get("india_salary_samples"),
                    "skills-demand-india.csv": 76, "tech-salaries-stated-india.csv": 25}
    item["rows_after_cleaning"] = source_after.get(path.name, 0 if "duplicate copy" in source.casefold() or "duplicate" in source.casefold() or "audit" in source.casefold() else None)
    return item

cleaning = json.loads((ROOT / "data" / "cleaning_summary.json").read_text(encoding="utf-8"))
files = [inspect(p) for p in sorted(ROOT.iterdir()) if p.is_file() and p.name in SOURCES]
def output_rows(name):
    path = ROOT / "data" / name
    if not path.exists(): return None
    with path.open("r", encoding="utf-8-sig", newline="") as f: return max(0, sum(1 for _ in csv.reader(f)) - 1)
manifest = {"generated_by": "app/build_source_manifest.py", "data_root": "workspace root", "sources": files,
            "normalized_outputs": {name: output_rows(name) for name in ("job_postings.csv", "posted_salary_samples.csv", "internships.csv", "portal_role_summary.csv")},
            "missing_inputs": ["PLFS occupational workforce extracts", "PMKVY/NAPS/Sector Skill Council training capacity and completion records", "verified NCO/NSQF mapping", "comparable district-level supply series"],
            "cleaning_summary": cleaning}
OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Wrote {OUT.relative_to(ROOT)} with {len(files)} supplied files")
