"""Normalize the Hugging Face first-rows preview into the project demand schema.

The viewer currently returns a preview only; this script intentionally does not
claim to retrieve the full dataset.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "data" / "naukri_first_rows.json"
target = ROOT / "data" / "job_postings.csv"
blob = json.loads(source.read_text(encoding="utf-8"))
rows = []
for item in blob.get("rows", []):
    r = item.get("row", {})
    location = (r.get("location") or "").strip()
    city = re.sub(r"^(hybrid|remote|work from home)\s*[-,:]?\s*", "", location, flags=re.I).strip()
    salary = (r.get("salary") or "").strip()
    vals = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", salary)]
    salary_month = ""
    if vals and not re.search(r"not\s+disclosed|competitive|as per", salary, re.I):
        low, high = (vals[0], vals[-1]) if len(vals) > 1 else (vals[0], vals[0])
        unit = 100000 if re.search(r"lac|lakh", salary, re.I) else 1000 if re.search(r"\bk\b|thousand", salary, re.I) else 1
        annual = re.search(r"\bpa\b|per annum|annually|/year|yearly", salary, re.I)
        monthly = re.search(r"\bpm\b|per month|monthly|/month", salary, re.I)
        if annual:
            salary_month = round(((low + high) / 2 * unit) / 12)
        elif monthly:
            salary_month = round((low + high) / 2 * unit)
    rows.append({
        "posting_id": r.get("jobId", ""), "source": "Naukri via princejhaa/naukri-jobs-dataset (Hugging Face first-rows preview)",
        "posted_date": (r.get("createdDate") or "")[:10], "employer": r.get("companyName", ""),
        "role": r.get("title", ""), "tags_and_skills": r.get("tagsAndSkills", ""),
        "sector": "", "state": "", "district": "", "city": city,
        "experience_band": r.get("experience", ""), "education": "", "salary_original": salary,
        "salary_monthly_inr": salary_month, "currency": r.get("currency", "INR"),
        "vacancy_count": r.get("vacancy", ""), "employment_type": r.get("jobType", ""),
        "nco_code": "", "nsqf_level": "", "source_url": r.get("jdURL", ""), "dedup_group": r.get("jobId", "")
    })
fields = list(rows[0].keys()) if rows else []
with target.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
print(f"Imported {len(rows)} preview postings to {target}")
print(f"Dataset endpoint truncated={blob.get('truncated')}; do not interpret as complete coverage")
