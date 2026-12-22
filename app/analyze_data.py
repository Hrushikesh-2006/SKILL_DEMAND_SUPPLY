"""Produce a reproducible descriptive report from the normalized workspace data."""
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

def read(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def percentile(values, p):
    if not values:
        return None
    values = sorted(values)
    return values[max(0, min(len(values)-1, round((len(values)-1)*p)))]

jobs = read("job_postings.csv")
skill_market = read("skill_demand_benchmarks.csv")
pay = read("salary_benchmarks.csv")
salary_sample = read("posted_salary_samples.csv")
internships = read("internships.csv")
sources = Counter(r["source"] for r in jobs)
cleaning = json.loads((DATA / "cleaning_summary.json").read_text(encoding="utf-8"))
cities = Counter(r["city"] for r in jobs if r.get("city"))
states = Counter(r["state"] for r in jobs if r.get("state"))
role_categories = Counter(r["role_category"] for r in jobs if r.get("role_category"))
fliar_sectors = Counter(r["sector"] for r in jobs if r.get("source") == "Fliar BI multi-sector 2026" and r.get("sector"))
skills = Counter()
for row in jobs:
    for skill in set(x.strip() for x in (row.get("tags_and_skills") or "").split("|") if x.strip()):
        skills[skill] += 1

naukri_pay = {}
for source in ("Naukri archive: naukri_data_scientist.jsonl", "Naukri archive: naukri_software_engineer.jsonl"):
    rows = [r for r in jobs if r["source"] == source]
    values = [int(r["salary_monthly_inr"]) for r in rows if r.get("salary_monthly_inr")]
    dates = [r["posted_date"] for r in rows if r.get("posted_date")]
    naukri_pay[source] = {
        "postings": len(rows), "disclosed_salary_rows": len(values),
        "median_inr_month": statistics.median(values) if values else None,
        "date_start": min(dates) if dates else None, "date_end": max(dates) if dates else None,
    }

jobspiq_overall = next((r for r in pay if r["group_type"] == "overall"), None)
experience_pay = [r for r in pay if r["group_type"] == "experience"]
role_family_pay = [r for r in pay if r["group_type"] == "role_family"]
skill_pay = [r for r in pay if r["group_type"] == "skill"]

fliar_groups = defaultdict(list)
fliar_all_monthly = []
for row in salary_sample:
    try:
        value = float(row["salary_mid_inr_month"])
        fliar_all_monthly.append(value)
        fliar_groups[(row.get("role_family") or "Unclassified", row.get("seniority") or "Unspecified")].append(value)
    except (ValueError, TypeError, KeyError):
        continue
fliar_pay = []
for (family, seniority), values in fliar_groups.items():
    fliar_pay.append({"role_family": family, "seniority": seniority, "sample_size": len(values),
                      "p25_inr_month": percentile(values, .25), "median_inr_month": statistics.median(values),
                      "p75_inr_month": percentile(values, .75)})
fliar_pay.sort(key=lambda x: x["sample_size"], reverse=True)

application_counts = [int(r["applications"]) for r in internships if r.get("applications")]
stipend_minima = [int(r["stipend_min_inr"]) for r in internships if r.get("stipend_min_inr")]
summary = {
    "total_job_records": len(jobs), "source_counts": dict(sources),
    "top_city_counts": cities.most_common(15), "top_state_region_counts": states.most_common(15), "fliar_sector_counts": fliar_sectors.most_common(20),
    "top_role_category_counts": role_categories.most_common(20), "top_tag_posting_counts": skills.most_common(25),
    "jobspiq_top_skills": [{k:r[k] for k in ("skill","active_jobs","share_of_tech_jobs_pct","as_of","window_days")} for r in skill_market[:15]],
    "jobspiq_pay": pay, "naukri_archive_pay": naukri_pay,
    "fliar_salary_sample_rows": len(salary_sample), "fliar_salary_overall_median_inr_month": statistics.median(fliar_all_monthly) if fliar_all_monthly else None,
    "fliar_salary_by_role_seniority": fliar_pay,
    "internship_rows": len(internships), "internship_application_records": len(application_counts),
    "internship_applications_total": sum(application_counts),
    "internship_applications_median": statistics.median(application_counts) if application_counts else None,
    "internship_stipend_minimum_median_raw_inr": statistics.median(stipend_minima) if stipend_minima else None,
    "workforce_supply_loaded": False, "training_supply_loaded": False,
    "duplicate_audit": cleaning.get("duplicate_audit", {}),
    "future_outlook": json.loads((DATA / "future_outlook.json").read_text(encoding="utf-8")) if (DATA / "future_outlook.json").exists() else {},
}
(DATA / "analysis_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

lines = [
    "# India skill demand and pay: first-pass analysis", "", "## Scope and method", "",
    f"The normalized job-posting table contains **{len(jobs):,} source records** from several datasets and periods. They are not active vacancies or a census of Indian hiring. Portal data were deduplicated by source IDs where available and exact normalized content where IDs were absent; Naukri archive duplicates were removed by job ID and exact content. No cross-platform vacancy matching was attempted.", "",
    "Demand, salary, internships, worker supply and training outputs are kept separate. PLFS workforce and formal training data are not present, so this analysis cannot calculate a valid demand–supply gap. Directional role outlook and pay scenarios are shown separately below.", "",
    "## Source coverage", "", "| Source | Records | Period / limitation |", "|---|---:|---|",
]
for source, count in sources.most_common():
    if "Fliar BI multi-sector" in source:
        period = "India-only; 2 Jan–30 Jun 2026; CC BY-NC 4.0"
    elif "naukri_data_scientist" in source:
        period = "Naukri archive; dates span 2015–2024; targeted data-science sample"
    elif "naukri_software_engineer" in source:
        period = "Naukri archive; dates span 2015–2024; targeted software-engineering sample"
    else:
        period = "Raw portal export; mostly relative dates; platform coverage differs"
    lines.append(f"| {source} | {count:,} | {period} |")
lines += [
    "", "The Naukri archives include malformed Unix-epoch dates that were blanked. The multi-sector feed includes some annual USD pay values; they remain USD and are excluded from INR summaries.",
    "", "## Demand signals", "", "### India technology skills snapshot", "",
    "The separate Jobspiq aggregate reports active-job counts over a 30-day window, as of 18 October 2026. It is not pooled with the job-posting records. Skill shares can overlap because a single job ad can request multiple skills.",
    "", "| Rank | Skill | Active jobs | Share of tech jobs |", "|---:|---|---:|---:|",
]
for rank, row in enumerate(skill_market[:12], 1):
    lines.append(f"| {rank} | {row['skill']} | {int(row['active_jobs']):,} | {row['share_of_tech_jobs_pct']}% |")
lines += ["", "Python, SQL, CI/CD, AWS and Microsoft Azure lead this snapshot.", "", "### Skills tagged in the combined postings", "",
          "These are exploratory counts across mixed source years, platforms, sectors and collection methods; they are not national vacancy totals.",
          "", "| Skill | Tagged postings |", "|---|---:|"]
for name, count in skills.most_common(15):
    lines.append(f"| {name} | {count:,} |")
lines += ["", "### Geography", "",
          "The largest single-city record counts are concentrated in major technology hubs. Multi-city source strings are not assigned to a single city. State names are available mainly in the 2026 multi-sector feed; district data are absent.",
          "", "| City | Postings |", "|---|---:|"]
for name, count in cities.most_common(10):
    lines.append(f"| {name} | {count:,} |")
lines += ["", "Top state/UT values where the source explicitly provides one:", "", "| State / UT | Postings |", "|---|---:|"]
for name, count in states.most_common(10):
    lines.append(f"| {name} | {count:,} |")
lines += ["", "### Sectors in the 2026 multi-sector source", "", "These counts use the supplied Fliar BI India extract only (Jan–Jun 2026); they do not include all hiring in each sector.", "", "| Sector | Postings |", "|---|---:|"]
for name, count in fliar_sectors.most_common(12):
    lines.append(f"| {name} | {count:,} |")

lines += ["", "## Pay", "", "### Jobspiq technology pay aggregates", "",
          "Source salary quartiles are annual LPA. Monthly equivalents divide annual pay by 12; they are not take-home pay. Counts refer to stated salaries. Skill and role groups overlap.",
          "", "| Segment | Group | Salary n | P25 (LPA) | Median (LPA) | P75 (LPA) | Median/month |", "|---|---|---:|---:|---:|---:|---:|"]
for row in [jobspiq_overall] + experience_pay + role_family_pay:
    if row:
        lines.append(f"| {row['group_type']} | {row['group']} | {int(row['stated_salaries']):,} | {row['lower_quartile_lpa']} | {row['median_lpa']} | {row['upper_quartile_lpa']} | ₹{round(float(row['median_inr_month'])):,} |")
python_pay = next((r for r in skill_pay if r["group"].casefold() == "python"), None)
aws_pay = next((r for r in skill_pay if r["group"].casefold() == "aws"), None)
sql_pay = next((r for r in skill_pay if r["group"].casefold() == "sql"), None)
llm_pay = next((r for r in skill_pay if "large language" in r["group"].casefold()), None)
if all((python_pay, aws_pay, sql_pay, llm_pay)):
    lines += ["", f"Skill salary groups report medians of {python_pay['median_lpa']} LPA for Python (n={python_pay['stated_salaries']}), {aws_pay['median_lpa']} LPA for AWS (n={aws_pay['stated_salaries']}), {sql_pay['median_lpa']} LPA for SQL (n={sql_pay['stated_salaries']}), and {llm_pay['median_lpa']} LPA for Large Language Models (n={llm_pay['stated_salaries']}). These do not measure a controlled skill premium: roles, seniority, location and employers are not held constant."]

lines += ["", "### Naukri archive pay disclosures", "", "| Archive | Postings | Disclosed pay rows | Median posted pay/month |", "|---|---:|---:|---:|"]
for source, row in naukri_pay.items():
    med = f"₹{round(row['median_inr_month']):,}" if row["median_inr_month"] else "—"
    lines.append(f"| {source.split(': ')[-1]} | {row['postings']:,} | {row['disclosed_salary_rows']:,} | {med} |")
lines += ["", "Advertised annual INR salary ranges are converted to monthly pay using their range midpoint. These are offers, not realized earnings.",
          "", "### India posted-salary sample", "",
          f"Fliar's sample includes **{len(salary_sample):,}** salaried postings from Jan 2024–Jun 2026. Its methodology confirms the min/mid/max values are INR per year; monthly values divide annual pay by 12. The sample's overall median is ₹{statistics.median(fliar_all_monthly):,.0f}/month. It is a fixed company subset from a 49,355-record salary dataset, so it describes disclosed postings in the sample rather than all workers. [Source methodology](https://fliarbi.com/datasets/india-salary-benchmarks-2026/).",
          "", "| Role family | Seniority | n | P25/month | Median/month | P75/month |", "|---|---|---:|---:|---:|---:|"]
for row in fliar_pay[:12]:
    lines.append(f"| {row['role_family']} | {row['seniority']} | {row['sample_size']:,} | ₹{row['p25_inr_month']:,.0f} | ₹{row['median_inr_month']:,.0f} | ₹{row['p75_inr_month']:,.0f} |")
data_groups = [r for r in fliar_pay if "data" in r["role_family"].casefold() or "analytics" in r["role_family"].casefold()]
if data_groups:
    row = max(data_groups, key=lambda r:r["sample_size"])
    lines.append(f"\nFor the largest Data & Analytics seniority group in this sample ({row['seniority']}), median posted pay is ₹{row['median_inr_month']:,.0f}/month (n={row['sample_size']:,}).")

lines += ["", "The multi-sector feed has 1,056 annual USD pay values, kept in USD. The separate Jobspiq snapshot has its own LPA-basis pay quartiles. Do not blend these samples without aligning collection windows, roles and salary bases.",
          "", "### Internships", "",
          f"The internship workbook has **{len(internships):,}** records and {len(application_counts):,} reported application counts (total {sum(application_counts):,}; median {statistics.median(application_counts):,.0f} per record). Reported stipend minima have a median of ₹{statistics.median(stipend_minima):,.0f}; the source does not state the stipend period, so values remain unconverted. Applications are interest in internship ads, not workforce supply."]

lines += ["", "## Future role outlook and salary scenarios", ""]
future = summary.get("future_outlook", {})
if future:
    lines += ["Role tiers combine the current India posting samples and the supplied October 2026 skill snapshot with the World Economic Forum's employer outlook through 2030. They are directional tiers, not national vacancy projections. The separate Fliar salary file is a fixed company subset of advertised annual INR salaries. Its future ranges are nominal scenarios with annual growth bounded from -2% to +8%, not guaranteed earnings.",
              "", "| Role | Outlook tier | Salary sample n | Observed median / month | 2030 base scenario / month | Scenario range / month |", "|---|---|---:|---:|---:|---:|"]
    for row in sorted(future.get("roles", []), key=lambda r: (r["outlook"] != "Very high", -r.get("salary_sample_n", 0))):
        def money(v): return f"₹{v:,.0f}" if v else "—"
        lines.append(f"| {row['title']} | {row['outlook']} | {row['salary_sample_n']:,} | {money(row['observed_median_inr_month'])} | {money(row['projected_2030_base_inr_month'])} | {money(row['projection_low_inr_month'])}–{money(row['projection_high_inr_month'])} |")
    model = future.get("salary_model", {})
    lines += ["", f"Salary model: {model.get('model')}; train n={model.get('n_train')}; later-period holdout n={model.get('n_test')}; median absolute error ₹{model.get('median_absolute_error_inr_month', 0):,.0f}/month; R² {model.get('r2')}. It predicts advertised salary groupings from role family, seniority, experience, location and industry; metrics are specific to this sample.",
              "", "The report and API expose a click-through role syllabus and a local TF-IDF retrieval guide. Curriculum modules are suggested learning paths, not accredited syllabi."]

lines += ["", "## Data quality and next analysis", "",
          "- The `.xls` files are CSV text; they were parsed accordingly. Identical salary CSV and internship XLSX copies were imported once.",
          "- 108 malformed Indeed rows with a recognizable comma-induced title shift were repaired. Unrecoverable salary strings were cleared rather than guessed.",
          "- Common skill aliases and casing were normalized. Raw source files remain unchanged.",
          "- The 100,009-row job sample copy was excluded; its 80,015 US records were out of India scope, and all 19,994 India IDs match the imported multi-sector India data. Identical salary and internship copies were imported once.",
          "- Fliar multi-sector and salary data are CC BY-NC 4.0; use them with attribution for non-commercial analysis.",
          "- PLFS workforce supply, PMKVY/NAPS/Sector Skill Council training outputs, district data, and verified NCO/NSQF mappings are not in the workspace.",
          "- No valid supply-gap ratio is available until comparable supply and training measures are loaded.",
          "", "## Reproducibility", "",
          "Run `py app/clean_all_sources.py`, `py app/build_forecasts.py`, then `py app/analyze_data.py` to rebuild normalized tables, validated model outputs, retrieval corpus and this report. See `data/IMPORT_NOTE.md`, `docs/data_dictionary.md` and `docs/source_register.md`."]
(ROOT / "india_skill_demand_supply_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Wrote report: {len(jobs):,} postings; {len(skill_market)} skills; {len(salary_sample):,} annual INR salary samples")
