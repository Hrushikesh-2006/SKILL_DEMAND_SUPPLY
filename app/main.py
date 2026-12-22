from pathlib import Path
from typing import Any
from functools import lru_cache
import json
import re

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

app = FastAPI(title="India Skills Intelligence API", version="0.1.0", description="Demand, workforce supply, training, and pay indicators with source coverage metadata.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])

POWERBI_FILES={"roles":"future_outlook.csv","skills":"powerbi_skill_demand.csv","sectors":"powerbi_sector_demand.csv","geography":"powerbi_geography.csv","salary":"powerbi_salary_by_role.csv","company_salary":"powerbi_company_salary_offers.csv"}

@app.get('/api/powerbi/exports')
def powerbi_exports():
    return {'items':[{'name':k,'file':v,'url':f'/api/powerbi/exports/{k}'} for k,v in POWERBI_FILES.items()]}

@app.get('/api/powerbi/exports/{name}')
def powerbi_export(name:str):
    filename=POWERBI_FILES.get(name)
    if not filename: raise HTTPException(status_code=404,detail='Unknown export')
    path=DATA/filename
    if not path.exists(): raise HTTPException(status_code=404,detail='Run app/build_powerbi_exports.py first')
    from fastapi.responses import FileResponse
    return FileResponse(path,media_type='text/csv',filename=filename)

FILES = {"demand": "job_postings.csv", "supply": "worker_supply.csv", "training": "training_supply.csv"}
BENCHMARKS = {"skill_market": "skill_demand_benchmarks.csv", "pay_benchmarks": "salary_benchmarks.csv", "internships": "internships.csv", "posted_salary_samples": "posted_salary_samples.csv"}

from threading import Lock

_load_lock = Lock()

def load(kind: str) -> pd.DataFrame:
    # Coalesce concurrent cold reads of large CSV files.
    with _load_lock:
        return _cached_load(kind)

@lru_cache(maxsize=8)
def _cached_load(kind: str) -> pd.DataFrame:
    filename = FILES.get(kind, BENCHMARKS.get(kind))
    if filename is None:
        raise HTTPException(status_code=404, detail="Unknown dataset")
    path = DATA / filename
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(path, low_memory=False, dtype={"posting_id":str})
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not read {path.name}: {exc}") from exc

load.cache_clear = _cached_load.cache_clear

def coverage(df: pd.DataFrame, kind: str) -> dict[str, Any]:
    result = {"status": "available" if not df.empty else "awaiting_data", "rows": int(len(df)), "file": FILES[kind]}
    if kind == "demand" and not df.empty and "source" in df:
        result["source"] = str(df["source"].dropna().iloc[0]) if df["source"].notna().any() else None
        result["coverage_note"] = "Multi-source historical and 2026 extracts are combined for exploration; periods, geography, duplicate rules and source coverage differ. Counts are records, not active national vacancies."
    return result

def records(df: pd.DataFrame) -> list[dict[str, Any]]:
    return df.astype(object).where(pd.notna(df), None).to_dict("records")

def json_safe(value: Any) -> Any:
    """Convert pandas/numpy nulls and scalar values into strict JSON-safe data."""
    if isinstance(value, dict): return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)): return [json_safe(v) for v in value]
    try:
        if pd.isna(value): return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        try: return value.item()
        except (ValueError, TypeError): pass
    return value

@app.get("/api/evidence/readiness")
def evidence_readiness_endpoint():
    """Report data prerequisites without presenting unsupported estimates as facts."""
    from app.evidence_readiness import evidence_readiness
    return evidence_readiness(DATA)


@app.get("/api/health")
def health():
    return {"status": "ok", "scope": "India", "datasets": {k: coverage(load(k), k) for k in FILES}}

@app.get("/api/overview")
def overview():
    demand, supply, training = (load(x) for x in ("demand", "supply", "training"))
    result: dict[str, Any] = {"scope": "India", "datasets": {k: coverage(df, k) for k, df in zip(FILES, (demand, supply, training))}, "metrics": {}}
    if not demand.empty:
        result["metrics"]["advertised_postings"] = int(len(demand))
        result["metrics"]["employers"] = int(demand["employer"].nunique()) if "employer" in demand else None
        result["metrics"]["median_posted_salary_inr_month"] = float(demand["salary_monthly_inr"].median()) if "salary_monthly_inr" in demand else None
        if "source" in demand:
            result["metrics"]["source_counts"] = {str(k): int(v) for k,v in demand["source"].fillna("Unknown").value_counts().items()}
        if "posted_date" in demand:
            dates=pd.to_datetime(demand["posted_date"],errors="coerce").dropna()
            result["metrics"]["dated_postings"] = int(len(dates))
            result["metrics"]["last_data_date"] = dates.max().date().isoformat() if len(dates) else None
            result["metrics"]["first_data_date"] = dates.min().date().isoformat() if len(dates) else None
    if not supply.empty:
        result["metrics"]["worker_observations"] = int(len(supply))
        result["metrics"]["median_observed_earnings_inr_month"] = float(supply["earnings_monthly_inr"].median()) if "earnings_monthly_inr" in supply else None
    if not training.empty:
        result["metrics"]["training_records"] = int(len(training))
        result["metrics"]["training_completions"] = int(training["completions"].fillna(0).sum()) if "completions" in training else None
    result["interpretation"] = "Online postings, worker survey observations, and training outputs are separate indicators. Do not calculate a gap ratio unless denominators, periods, and geographic coverage are comparable."
    return result

def _filter_records(df: pd.DataFrame, role: str | None = None, location: str | None = None,
                   experience: str | None = None, source: str | None = None,
                   sector: str | None = None, query: str | None = None) -> pd.DataFrame:
    """Apply case-insensitive filters only to fields present in the supplied records."""
    for field, value in (("role", role), ("experience_band", experience), ("source", source), ("sector", sector)):
        if value and field in df:
            df = df[df[field].fillna("").astype(str).str.casefold().str.contains(value.casefold(), regex=False)]
    if location:
        cols = [c for c in ("city", "state", "location_raw") if c in df]
        if cols:
            mask = pd.Series(False, index=df.index)
            for col in cols:
                mask |= df[col].fillna("").astype(str).str.casefold().str.contains(location.casefold(), regex=False)
            df = df[mask]
    if query:
        cols = [c for c in ("role", "employer", "tags_and_skills", "location_raw", "experience_band") if c in df]
        if cols:
            mask = pd.Series(False, index=df.index)
            for col in cols:
                mask |= df[col].fillna("").astype(str).str.casefold().str.contains(query.casefold(), regex=False)
            df = df[mask]
    return df

@app.get("/api/explorer/options")
def explorer_options():
    df = load("demand")
    def values(field: str, limit: int = 120) -> list[str]:
        if field not in df: return []
        counts=df[field].dropna().astype(str).str.strip().value_counts()
        return sorted([x for x in counts.head(limit).index if x and not re.search(r"\d", x)],key=str.casefold)
    locations=set()
    for c in ("city","state"):
        if c in df:
            locations.update(df[c].dropna().astype(str).str.strip().value_counts().head(150).index)
    locations=sorted([x for x in locations if x and not re.search(r"\d",x)],key=str.casefold)
    return {"roles": values("role",300), "locations": locations, "experience": values("experience_band",80), "sources": values("source",30), "sectors": values("sector",100)}

@app.get("/api/explorer/roles")
def explorer_roles(location: str | None = None, experience: str | None = None,
                   sector: str | None = None, source: str | None = None,
                   query: str | None = None):
    df = load("demand")
    if df.empty: return {"status":"awaiting_data", "total":0, "items":[]}
    df = _filter_records(df, location=location, experience=experience, sector=sector, source=source, query=query)
    if df.empty: return {"status":"available", "total":0, "items":[]}
    out = df.groupby("role", dropna=True).agg(postings=("posting_id","nunique"), employers=("employer","nunique"), salary_samples=("salary_monthly_inr", "count")).reset_index() if "posting_id" in df and "employer" in df and "salary_monthly_inr" in df else df.groupby("role").size().rename("postings").reset_index()
    if "salary_monthly_inr" in df:
        pay = pd.to_numeric(df["salary_monthly_inr"], errors="coerce")
        if "currency" in df:
            pay = pay.where(df.currency.eq("INR"))
        stats = pay.groupby(df.role).quantile([.25,.5,.75]).unstack().rename(
            columns={.25:"p25_inr_month",.5:"median_inr_month",.75:"p75_inr_month"})
        out=out.merge(stats,on="role",how="left")
    out=out.sort_values("postings",ascending=False).head(150)
    return {"status":"available", "total":int(len(df)), "items":records(out)}

@app.get("/api/explorer/role")
def explorer_role(role: str = Query(min_length=1), location: str | None = None, experience: str | None = None):
    df=load("demand")
    if df.empty:return {"status":"awaiting_data", "items":[]}
    df=_filter_records(df, role=role, location=location, experience=experience)
    if df.empty:return {"status":"available", "items":[], "skills":[], "employers":[], "note":"No matching supplied job records."}
    skills={};
    for _,row in df.iterrows():
        for skill in (str(row.get("tags_and_skills")).split("|") if pd.notna(row.get("tags_and_skills")) else []):
            skill=skill.strip()
            if skill:skills[skill]=skills.get(skill,0)+1
    top_skills=sorted(({"skill":k,"postings":v} for k,v in skills.items()),key=lambda x:(-x["postings"],x["skill"]))[:20]
    excerpt_col=next((x for x in ("job_description","description","jd_text","description_text") if x in df),None)
    excerpts=[]
    for _,r in df[df.get("source_url",pd.Series(index=df.index,dtype=str)).fillna("").ne("")].head(20).iterrows():
        excerpt=str(r.get(excerpt_col))[:700] if excerpt_col and pd.notna(r.get(excerpt_col)) else ""
        excerpts.append({"record_id":r.get("posting_id"),"employer":r.get("employer"),"experience":r.get("experience_band"),"source":r.get("source"),"url":r.get("source_url"),"excerpt":excerpt or "This source record contains role metadata; no job description text was supplied in this table."})
    employers=df["employer"].dropna().astype(str); employers=employers[employers.str.strip().ne("")]
    return json_safe({"status":"available","role":role,"postings":int(df["posting_id"].nunique()) if "posting_id" in df else int(len(df)),"salary_samples":int(pd.to_numeric(df.get("salary_monthly_inr"),errors="coerce").notna().sum()),"employers":sorted(employers.value_counts().head(15).to_dict().items(),key=lambda x:-x[1]),"skills":top_skills,"records":excerpts,"sources":sorted(df["source"].dropna().astype(str).unique().tolist()) if "source" in df else []})

@app.get("/api/explorer/salary")
def explorer_salary(role: str | None = None, location: str | None = None, experience: str | None = None):
    df=load("demand")
    if df.empty:return {"status":"awaiting_data","sample_size":0,"items":[]}
    df=_filter_records(df,role=role,location=location,experience=experience)
    df=df.assign(salary=pd.to_numeric(df.get("salary_monthly_inr"),errors="coerce"),currency=df.get("currency",pd.Series("",index=df.index)).fillna(""))
    df=df[df["salary"].notna() & df["currency"].str.upper().eq("INR")]
    if df.empty:return {"status":"available","sample_size":0,"items":[],"note":"No comparable disclosed monthly INR pay in the selected job records."}
    vals=df["salary"]
    return {"status":"available","currency":"INR","period":"month","sample_size":int(len(vals)),"median":float(vals.median()),"p25":float(vals.quantile(.25)),"p75":float(vals.quantile(.75)),"small_sample":len(vals)<30,"note":"Explicit INR monthly pay or annual INR converted from disclosed ranges. USD salary records are excluded; undisclosed pay remains in posting counts."}

@app.get("/api/internship-search")
def internship_search(query: str | None = None, location: str | None = None, skill: str | None = None):
    df=load("internships")
    if df.empty:return {"status":"awaiting_data","total":0,"items":[]}
    for col,val in (("role",query),("location",location),("skills",skill)):
        if val and col in df:df=df[df[col].fillna("").astype(str).str.casefold().str.contains(val.casefold(),regex=False)]
    return {"status":"available","total":int(len(df)),"items":records(df.head(300))}

SKILL_ALIASES = {"ms excel":"Microsoft Excel","microsoft excel":"Microsoft Excel","excel":"Microsoft Excel","js":"JavaScript","javascript":"JavaScript","java":"Java","powerbi":"Power BI","power bi":"Power BI","sql":"SQL","py":"Python","python 3":"Python"}
TECH_TERMS = ("software","developer","engineer","data"," it","technology","cyber","cloud","machine learning","ai ","qa ","devops","network","programmer")

def canonical_skill(value: str) -> str:
    key=re.sub(r"\s+"," ",str(value).strip().casefold())
    return SKILL_ALIASES.get(key, str(value).strip())

def skill_requirement_status(description: str, skill: str) -> str:
    if not description: return "unspecified"
    terms=skill.lower().split()
    at=description.casefold().find(terms[0])
    if at < 0: return "unspecified"
    excerpt=description[max(0,at-100):at+180].casefold()
    if re.search(r"required|must have|mandatory|proficien(?:t|cy) in",excerpt): return "required"
    if re.search(r"preferred|nice to have|good to have|bonus",excerpt): return "preferred"
    return "unspecified"

@app.get("/api/skills/demand")
def skills_demand(role: str | None = None, sector: str | None = None, location: str | None = None,
                  experience: str | None = None, date_from: str | None = None, date_to: str | None = None,
                  data_type: str = Query(default="jobs", pattern="^(jobs|internships)$"), source: str | None = None):
    internships=data_type == "internships"
    df=load("internships" if internships else "demand")
    if df.empty:return {"status":"awaiting_data","items":[],"rising_status":"Insufficient history to compare periods"}
    role_col="role"; skill_col="skills" if internships else "tags_and_skills"
    for col,val in ((role_col,role),("experience_band",experience),("source",source)):
        if val and col in df: df=df[df[col].fillna("").astype(str).str.casefold().str.contains(val.casefold(),regex=False)]
    location_col="location" if internships else None
    if location:
        cols=[c for c in ((location_col,) if internships else ("city","state","location_raw")) if c and c in df]
        mask=pd.Series(False,index=df.index)
        for col in cols: mask |= df[col].fillna("").astype(str).str.casefold().str.contains(location.casefold(),regex=False)
        df=df[mask]
    if sector:
        if sector.casefold() in ("tech","non-tech","non tech"):
            col="role" if internships else "role"
            classified=df[col].fillna("").astype(str).str.casefold().apply(lambda s:any(t in s for t in TECH_TERMS))
            df=df[classified if sector.casefold()=="tech" else ~classified]
    date_col="opportunity_date_raw" if internships else "posted_date"
    parsed=pd.to_datetime(df.get(date_col,pd.Series(index=df.index,dtype=object)),errors="coerce")
    if date_from:
        lower=pd.to_datetime(date_from,errors="coerce")
        if pd.notna(lower): df=df[parsed>=lower]; parsed=parsed.loc[df.index]
    if date_to:
        upper=pd.to_datetime(date_to,errors="coerce")
        if pd.notna(upper): df=df[parsed<=upper]; parsed=parsed.loc[df.index]
    id_col="internship_id" if internships else "posting_id"
    ids=df[id_col].fillna("").astype(str) if id_col in df else pd.Series(df.index.astype(str),index=df.index)
    if skill_col not in df:return {"status":"awaiting_data","items":[],"rising_status":"Insufficient dated comparable periods"}
    has=df[skill_col].fillna("").astype(str).str.strip().ne("")
    skill_df=df[has].copy(); denominator=int(ids.loc[skill_df.index].replace("","__missing_id").nunique())
    names={}; status_counts={}
    descriptions=skill_df.get("job_description",pd.Series("",index=skill_df.index)).fillna("").astype(str)
    for idx,raw in skill_df[skill_col].items():
        pid=str(df.at[idx,id_col]) if id_col in df and pd.notna(df.at[idx,id_col]) else str(idx)
        description=str(descriptions.loc[idx])
        for item in re.split(r"[|,;]",str(raw)):
            skill=canonical_skill(item)
            if skill:
                names.setdefault(skill,set()).add(pid)
                status=status_counts.setdefault(skill,{"required":0,"preferred":0,"unspecified":0})
                status[skill_requirement_status(description,skill)] += 1
    rows=[]
    for name,posting_ids in names.items():
        count=len(posting_ids)
        statuses=status_counts[name]
        rows.append({"skill":name,"postings":count,"share_pct":round(count/denominator*100,2) if denominator else None,"required":statuses["required"],"preferred":statuses["preferred"],"unspecified":statuses["unspecified"],"requirement_status":"unspecified unless explicit language is detected"})
    rows.sort(key=lambda x:(-x["postings"],x["skill"].casefold()))
    valid=parsed.dropna()
    sources=sorted(df.get("source",pd.Series(["Internshala"]*len(df),index=df.index)).dropna().astype(str).unique().tolist())
    coverage={"total_records":int(len(df)),"with_usable_skill_data":denominator,"without_usable_skill_data":int(df[id_col].nunique()-denominator) if id_col in df else int(len(df)-denominator),"dates_available":int(valid.shape[0]),"earliest_date":valid.min().date().isoformat() if len(valid) else None,"latest_date":valid.max().date().isoformat() if len(valid) else None,"sources":sources,"market_basis":"Observed postings with supplied skill tags; salary-only tables excluded."}
    # Rise requires two consecutive, fully observed three-month windows with the
    # same source and >=30 skill-bearing records in each. Missing months are never zero-filled.
    rising=[]; rising_status="Insufficient history to compare periods"
    if not internships and "posted_date" in df:
        dated=df.loc[valid.index].copy(); dated["_month"]=valid.dt.to_period("M").astype(str)
        if len(dated):
            months=sorted(dated["_month"].unique())
            if len(months)>=6:
                recent=months[-6:]
                month_periods=[pd.Period(m,freq="M") for m in recent]
                consecutive=all(month_periods[i+1]-month_periods[i]==1 for i in range(len(month_periods)-1))
                groups=dated.groupby("source") if "source" in dated else [("all",dated)]
                for src,grp in groups:
                    if not consecutive: break
                    present=set(grp["_month"])
                    if not set(recent).issubset(present):continue
                    a=grp[grp["_month"].isin(recent[:3])]; b=grp[grp["_month"].isin(recent[3:])]
                    da=a[a[skill_col].fillna("").astype(str).str.strip().ne("")]; db=b[b[skill_col].fillna("").astype(str).str.strip().ne("")]
                    if len(da)<30 or len(db)<30:continue
                    def shares(sub):
                        total=sub[id_col].nunique(); counts={}
                        for pid,raw in zip(sub[id_col].astype(str),sub[skill_col].fillna("")):
                            for x in re.split(r"[|,;]",str(raw)):
                                s=canonical_skill(x)
                                if s:counts.setdefault(s,set()).add(pid)
                        return {k:len(v)/total for k,v in counts.items()} if total else {}
                    sa,sb=shares(da),shares(db)
                    rising=sorted(({"skill":k,"share_change_pct_points":round((sb.get(k,0)-sa.get(k,0))*100,2),"source":str(src),"period_a":f"{recent[0]}–{recent[2]}","period_b":f"{recent[3]}–{recent[5]}","sample_a":int(da[id_col].nunique()),"sample_b":int(db[id_col].nunique())} for k in set(sa)|set(sb)),key=lambda x:(-x["share_change_pct_points"],x["skill"]))[:10]
                    rising_status="Comparable observed windows available";break
    return json_safe({"status":"available","data_type":data_type,"sector_method":"Tech/non-tech is a role-title keyword grouping for exploration, not a formal occupation classification.","denominator":denominator,"coverage":coverage,"items":rows[:100],"rising_status":rising_status,"rising_skills":rising,"dates_used":"Rows without parseable dates are retained unless a date filter is applied; gaps are not treated as zero."})

@app.get("/api/skills/recommendations")
def skill_recommendations(role: str = Query(min_length=1), location: str | None = None,
                          experience: str | None = None, current_skills: str = "", statuses: str = ""):
    df=load("demand"); df=_filter_records(df,role=role,location=location,experience=experience)
    if df.empty:return {"status":"sparse","role":role,"observed_postings":0,"recommendations":[],"message":"No matching observed job requirements; general study guidance is available without a demand ranking."}
    found={}; usable_ids=set()
    for idx,row in df.iterrows():
        pid=str(row.get("posting_id") or idx)
        tags=str(row.get("tags_and_skills") or "").strip()
        if tags: usable_ids.add(pid)
        for raw in re.split(r"[|,;]",tags):
            skill=canonical_skill(raw)
            if skill:found.setdefault(skill,set()).add(pid)
    known={canonical_skill(x).casefold() for x in current_skills.split("|") if x.strip()}
    status_pairs={canonical_skill(pair.split(":",1)[0]).casefold():pair.split(":",1)[1] for pair in statuses.split("|") if ":" in pair}
    candidates=[]
    for skill,posting_ids in found.items():
        count=len(posting_ids)
        current_status=status_pairs.get(skill.casefold(),"New")
        if current_status=="Can Demonstrate" or (skill.casefold() in known and current_status!="Learning"):continue
        # Rank by observed within-role frequency, then reward prerequisites that
        # commonly unlock later listed skills; this is a study-order heuristic.
        foundational=skill.casefold() in {"sql","microsoft excel","python","communication","statistics","data analysis","customer relationship management"}
        candidates.append((count,foundational,skill))
    candidates.sort(key=lambda x:(-x[0],not x[1],x[2].casefold()))
    n=int(df["posting_id"].nunique()) if "posting_id" in df else len(df)
    denominator=len(usable_ids)
    rec=[]
    for count,foundational,skill in candidates:
        if len(rec)>=3:break
        state=status_pairs.get(skill.casefold(),"New")
        rec.append({"skill":skill,"status":state,"postings":int(count),"share_pct":round(count/denominator*100,2) if denominator else None,"reason":f"Mentioned in {count} of {denominator} matching role postings with parsed skill tags ({round(count/denominator*100,2) if denominator else 0}%); {'a foundational topic in the suggested study sequence' if foundational else 'a frequently observed role skill'}. This ranks study relevance, not hiring probability."})
    return {"status":"available" if rec else "sparse","role":role,"location":location,"observed_postings":n,"skill_tag_postings":denominator,"recommendations":rec,"note":"Observed skill tags are not guaranteed requirements; requirement preference is unspecified unless explicit wording is present."}

ROADMAPS={
 "sql":("A language for asking structured questions of relational tables.","Reporting, analytics, operations, product, finance and many data roles.","Basic table and row concepts; spreadsheet familiarity helps but is not required.",[("Prerequisites","Find columns and rows in a small table.","Identify the grain and key of a sample orders table.","State what one row represents and name a stable key."),("Fundamentals","Write SELECT, WHERE, GROUP BY and ORDER BY queries.","Answer three questions from a small sample dataset.","Query results match a hand-counted check."),("Hands-on practice","Join related tables, then use CTEs and window functions.","Join orders to customers, deduplicate, rank monthly sales.","Row counts do not inflate; explain partition and sort columns."),("Portfolio project","Build a small business report from multiple tables.","Create a monthly sales and repeat-customer report.","Include query files, definitions, validation totals and caveats."),("Self-check","Explain and validate each result.","Reconcile one metric to a direct count and describe a limitation.","A peer can rerun the query and reproduce the reported total.")]),
 "microsoft excel":("A spreadsheet tool for organizing, checking and summarizing tabular data.","Operations, finance, sales, HR, analysis and administrative work.","Comfort with files, tables and basic arithmetic.",[("Prerequisites","Understand cells, rows, columns and data types.","Clean a small contact list and mark missing values.","Sort and filter without breaking row relationships."),("Fundamentals","Use formulas, references, tables and basic charts.","Build a weekly tracker with SUMIFS and IF.","Recalculate a result manually for a few rows."),("Hands-on practice","Use lookups, pivots and data validation.","Summarize a small sales funnel by stage and owner.","Pivot totals reconcile to source rows; duplicates are handled."),("Portfolio project","Build an Excel funnel dashboard.","Track leads, conversion stages and weekly changes.","Show definitions, source date and one validated insight."),("Self-check","Explain assumptions and spot formula errors.","Test blank cells, duplicate records and unusual values.","A reviewer can change an input and see the expected update.")]),
 "python":("A programming language used to automate tasks and work with data.","Data, software, automation, testing and some operations workflows.","Basic computer/file use; no programming is assumed.",[("Prerequisites","Use variables, conditions and loops.","Write a small script that totals values in a list.","Explain each variable and test an empty input."),("Fundamentals","Use functions, collections, files and error handling.","Read a CSV and validate required columns.","Malformed rows produce a clear message."),("Hands-on practice","Transform data and write repeatable checks.","Clean categories and compute grouped summaries.","Results reconcile against a small manual sample."),("Portfolio project","Create a reproducible analysis or utility.","Build a local report with documented inputs and outputs.","Another person can rerun it and reproduce the results."),("Self-check","Test edge cases and describe limitations.","Add tests for missing, duplicate and unusual values.","Tests pass and known limitations are documented.")]),
 "communication":("Sharing information clearly and checking that others understand it.","Sales, support, operations, management, health, education and technical teams.","A real audience and a clear purpose for the message.",[("Prerequisites","Identify audience, goal and key point.","Summarize a task in three sentences.","A reader can state the goal and next action."),("Fundamentals","Organize evidence and use plain language.","Write a short update with context, evidence and action.","Each claim has supporting evidence."),("Hands-on practice","Listen, clarify and respond to questions.","Role-play a customer handoff and summarize needs.","The handoff captures the request and agreed next step."),("Portfolio project","Create a short findings note for a work sample.","Explain one operational issue with a chart and recommendation.","Recommendation follows from the displayed evidence."),("Self-check","Revise for accuracy, tone and accessibility.","Ask a peer to identify the main point and ambiguity.","The peer gets the same key meaning without extra context.")]),
 "customer relationship management":("A structured way to record customer and lead interactions, commonly in CRM-style systems.","Sales, customer success, recruiting, support and sales operations.","Basic workflow stages and consistent record keeping.",[("Prerequisites","Define a lead, owner and funnel stage.","Sketch a simple lead journey.","Each stage has an entry and exit condition."),("Fundamentals","Track activity, ownership and next steps.","Create sample records in a spreadsheet.","Each open record has an owner and dated next action."),("Hands-on practice","Summarize conversion and aging by stage.","Build a funnel view without counting duplicate leads twice.","Unique lead totals reconcile at each stage."),("Portfolio project","Build a CRM-style lead tracker and funnel dashboard.","Add pipeline, stage changes and a findings note.","A reviewer can follow a lead and reproduce conversion metrics."),("Self-check","Review data quality and process assumptions.","Test duplicates, missing owners and stale records.","Exceptions are visible and documented.")])
}

@app.get("/api/skills/roadmap")
def skill_roadmap(skill: str = Query(min_length=1)):
    canonical=canonical_skill(skill); key=canonical.casefold()
    info=ROADMAPS.get(key)
    if not info:
        info=(f"{canonical} is a skill label found in the supplied role posting tags.","Used in roles that request this skill; specific work depends on the posting.","The dataset does not define a verified prerequisite sequence for this skill.",[("Prerequisites","Review the role context and define a small task using this skill.",f"Find one supplied posting that mentions {canonical} and translate the requirement into a practice task.","The task is concrete and you can explain what success looks like."),("Fundamentals",f"Learn the basic concepts and vocabulary for {canonical}.",f"Write a short explanation and complete a small beginner exercise in {canonical}.","You can explain the terms without copying a definition."),("Hands-on practice",f"Apply {canonical} to a realistic but low-risk example.",f"Create a small work sample that uses {canonical}.","The sample works and includes a validation check."),("Portfolio project",f"Show how {canonical} contributes to a role task.",f"Build a documented project demonstrating {canonical}.","A reviewer can understand the inputs, output and limitations."),("Self-check","Review the work against the role context.",f"Explain your choices and one limitation of the {canonical} work sample.","You can reproduce and discuss the result.")])
    about,uses,prereq,steps=info
    return {"status":"available","skill":canonical,"what_is_it":about,"where_used":uses,"what_first":prereq,"resource_policy":"No external resource URLs are included because none are verified in the supplied material. Search phrases are provided as general guidance.","search_phrases":[f"{canonical} beginner exercises",f"{canonical} practice project for {skill}"],"steps":[{"step":name,"what_to_learn":learn,"exercise":exercise,"pass_criterion":criterion,"hours_weight":w} for (name,learn,exercise,criterion),w in zip(steps,[.1,.2,.3,.25,.15])],"evidence":"Role tags from supplied postings support observed demand counts; this learning sequence is general study guidance, not market evidence."}

@app.get("/api/roles/compare")
def compare_roles(role_a: str = Query(min_length=1), role_b: str = Query(min_length=1), location: str | None = None, experience: str | None = None):
    df=load("demand")
    profiles=[]
    for name in (role_a,role_b):
        part=_filter_records(df,role=name,location=location)
        skills=set()
        for value in part.get("tags_and_skills",pd.Series(dtype=str)).fillna("").astype(str):
            skills.update(canonical_skill(x) for x in re.split(r"[|,;]",value) if x.strip())
        exp=part.get("experience_band",pd.Series(dtype=str)).fillna("").astype(str)
        entry=int(exp.str.contains(r"entry|fresher|0\s*[-–to ]\s*2|0\s*years",case=False,regex=True).sum())
        profiles.append({"role":name,"observed_postings":int(part["posting_id"].nunique()) if not part.empty and "posting_id" in part else int(len(part)),"skill_postings":int(part.get("tags_and_skills",pd.Series(index=part.index,dtype=str)).fillna("").astype(str).str.strip().ne("").sum()),"skills":sorted(skills),"experience_examples":exp.value_counts().head(8).to_dict(),"entry_level_matches":entry})
    common=sorted(set(profiles[0]["skills"]) & set(profiles[1]["skills"]))
    for profile in profiles:
        profile["unique_skills"]=sorted(set(profile["skills"])-set(common))
    pay=[]
    sample=load("posted_salary_samples")
    for name in (role_a,role_b):
        subset=sample[sample.get("job_title",pd.Series(index=sample.index,dtype=str)).fillna("").astype(str).str.casefold().str.contains(name.casefold(),regex=False)]
        if location and "city" in subset: subset=subset[subset.city.fillna("").astype(str).str.casefold().str.contains(location.casefold(),regex=False)]
        if experience and "experience_band" in subset: subset=subset[subset.experience_band.fillna("").astype(str).str.casefold().str.contains(experience.casefold(),regex=False)]
        values=pd.to_numeric(subset.get("salary_mid_inr_month"),errors="coerce").dropna()
        enough=bool(experience) and len(values)>=5
        pay.append({"role":name,"sample_size":int(len(values)),"currency":"INR","period":"month","median":float(values.median()) if enough else None,"status":"available for selected city and experience; n≥5" if enough else "Insufficient comparable pay sample; select experience and require n≥5"})
    comparable=bool(experience) and len(pay)==2 and all(x["sample_size"]>=5 for x in pay)
    if not comparable:
        for item in pay:
            item["median"]=None
            item["status"]="No side-by-side pay comparison: both roles need selected city/experience and n≥5"
    return {"status":"available","location":location,"experience":experience,"profiles":profiles,"overlapping_skills":common,"advertised_pay":pay,"pay_note":"Advertised pay appears only when both roles can be compared at the selected city and experience with n≥5 each. Salary sample is separate from job counts and internship stipends.","projects":[{"role":name,"idea":("Build a CRM-style lead tracker, an Excel funnel dashboard and a short findings note." if re.search(r"sales|account|business development|marketing",name,re.I) else f"Build a small, documented work sample for {name} using a task seen in the supplied job requirements."),"milestones":["Define a realistic question and input data","Build and validate the work sample","Write a short findings note"],"skills":p["skills"][:6],"rubric":["Correctness and checks","Clear explanation","Reproducible work","Honest limitations"]} for name,p in zip((role_a,role_b),profiles)]}

@app.get("/api/skills")
def skills(geography: str | None = None, sector: str | None = None):
    df = load("demand")
    skill_col = "skill" if "skill" in df else "tags_and_skills" if "tags_and_skills" in df else None
    if df.empty or not skill_col:
        return {"status": "awaiting_data", "items": []}
    for col, val in (("geography", geography), ("sector", sector)):
        if val and col in df:
            df = df[df[col].astype(str).str.casefold() == val.casefold()]
    df = df.assign(skill=df[skill_col].fillna("").astype(str).str.split(r"[,;|]")).explode("skill")
    df["skill"] = df["skill"].str.strip()
    df = df[df["skill"].ne("")]
    grouped = df.groupby("skill", dropna=True).agg(postings=("posting_id", "nunique") if "posting_id" in df else ("skill", "size"), employers=("employer", "nunique") if "employer" in df else ("skill", "size")).reset_index()
    if "salary_monthly_inr" in df:
        salary = df.groupby("skill")["salary_monthly_inr"].agg(median_salary_inr_month="median").reset_index()
        grouped = grouped.merge(salary, on="skill", how="left")
    return {"status": "available", "items": records(grouped.sort_values("postings", ascending=False))}

@app.get("/api/geography")
def geography(level: str = Query(default="state", pattern="^(state|district|city)$")):
    df = load("demand")
    if df.empty or (level not in df and not (level == "city" and "city" in df)):
        return {"status": "awaiting_data", "level": level, "items": []}
    df = df[df[level].notna() & df[level].astype(str).str.strip().ne("")]
    df = df[df[level].astype(str).str.fullmatch(r"[A-Za-z][A-Za-z .()/&'-]{1,44}")]
    if df.empty:
        return {"status": "awaiting_data", "level": level, "items": []}
    result = df.groupby(level, dropna=True).size().rename("postings").reset_index().sort_values("postings", ascending=False)
    return {"status": "available", "level": level, "items": result.to_dict("records")}

@app.get("/api/sectors")
def sectors():
    df = load("demand")
    if df.empty or "sector" not in df:
        return {"status": "awaiting_data", "items": []}
    df = df[df["sector"].notna() & df["sector"].astype(str).str.strip().ne("")]
    if "source" in df:
        df = df[df["source"].eq("Fliar BI multi-sector 2026")]
    if df.empty:
        return {"status": "awaiting_data", "items": []}
    result = df.groupby("sector").size().rename("postings").reset_index().sort_values("postings", ascending=False)
    return {"status": "available", "source": "Fliar BI multi-sector India postings, Jan–Jun 2026", "items": result.to_dict("records")}

@app.get("/api/salaries")
def salaries(skill: str | None = None, geography: str | None = None):
    df = load("demand")
    if df.empty or "salary_monthly_inr" not in df:
        return {"status": "awaiting_data", "items": []}
    df["salary_monthly_inr"] = pd.to_numeric(df["salary_monthly_inr"], errors="coerce")
    if geography:
        geo_col = "city" if "city" in df and df["city"].astype(str).str.casefold().eq(geography.casefold()).any() else "state" if "state" in df else None
        if geo_col:
            df = df[df[geo_col].astype(str).str.casefold() == geography.casefold()]
    if "skill" not in df and "tags_and_skills" in df:
        df = df.assign(skill=df["tags_and_skills"].fillna("").astype(str).str.split(r"[,;|]")).explode("skill")
        df["skill"] = df["skill"].str.strip()
        df = df[df["skill"].ne("")]
    if skill and "skill" in df:
        df = df[df["skill"].astype(str).str.casefold() == skill.casefold()]
    dims = [c for c in ("skill", "role", "experience_band", "state", "city") if c in df]
    if not dims:
        dims = ["skill"] if "skill" in df else []
    if not dims:
        return {"status": "awaiting_data", "items": []}
    out = df.groupby(dims)["salary_monthly_inr"].agg(sample_size="count", p25=lambda x: x.quantile(.25), median="median", p75=lambda x: x.quantile(.75)).reset_index()
    return {"status": "available", "currency": "INR", "period": "month", "items": records(out)}

@app.get("/api/skill-market")
def skill_market():
    df = load("skill_market")
    if df.empty:
        return {"status": "awaiting_data", "items": []}
    return {"status": "available", "source": "Jobspiq India tech jobs aggregate", "items": records(df.sort_values("active_jobs", ascending=False))}

@app.get("/api/pay-benchmarks")
def pay_benchmarks(group_type: str | None = None):
    df = load("pay_benchmarks")
    if df.empty:
        return {"status": "awaiting_data", "items": []}
    if group_type and "group_type" in df:
        df = df[df["group_type"].astype(str).str.casefold() == group_type.casefold()]
    return {"status": "available", "source": "Jobspiq India tech salary aggregate", "currency": "INR", "period": "month", "items": records(df)}

@app.get("/api/posting-pay")
def posting_pay():
    df = load("demand")
    if df.empty or "salary_monthly_inr" not in df:
        return {"status": "awaiting_data", "items": []}
    df["salary_monthly_inr"] = pd.to_numeric(df["salary_monthly_inr"], errors="coerce")
    df = df[df["salary_monthly_inr"].notna() & df["currency"].astype(str).str.upper().eq("INR")]
    if df.empty:
        return {"status": "awaiting_data", "items": []}
    out = df.groupby("source")["salary_monthly_inr"].agg(sample_size="count", p25=lambda x: x.quantile(.25), median="median", p75=lambda x: x.quantile(.75)).reset_index().sort_values("sample_size", ascending=False)
    return {"status": "available", "currency": "INR", "period": "month", "note": "Advertised annual INR ranges converted from range midpoint; these are not observed earnings.", "items": records(out)}

@app.get("/api/internships")
def internships():
    df = load("internships")
    if df.empty:
        return {"status": "awaiting_data"}
    applications = pd.to_numeric(df.get("applications"), errors="coerce")
    stipend_min = pd.to_numeric(df.get("stipend_min_inr"), errors="coerce").dropna()
    stipend_max = pd.to_numeric(df.get("stipend_max_inr"), errors="coerce").dropna()
    top_roles = df.groupby("role").size().sort_values(ascending=False).head(10)
    return {"status": "available", "records": int(len(df)), "application_records": int(applications.notna().sum()), "applications_total": int(applications.sum()), "applications_median_per_record": float(applications.median()), "stipend_period": "unspecified in source", "stipend_min_median_raw_inr": float(stipend_min.median()) if len(stipend_min) else None, "stipend_max_median_raw_inr": float(stipend_max.median()) if len(stipend_max) else None, "top_roles": [{"role": k, "listings": int(v)} for k, v in top_roles.items()]}

@app.get("/api/posted-salary-sample")
def posted_salary_sample():
    df = load("posted_salary_samples")
    if df.empty:
        return {"status": "awaiting_data"}
    values = pd.to_numeric(df.get("salary_mid_inr_month"), errors="coerce").dropna()
    months = df.get("posted_month", pd.Series(dtype=str)).dropna().astype(str)
    family = df.get("role_family", pd.Series("Unclassified", index=df.index)).fillna("Unclassified")
    seniority = df.get("seniority", pd.Series("Unspecified", index=df.index)).fillna("Unspecified")
    temp = pd.DataFrame({"role_family": family, "seniority": seniority, "salary_month": pd.to_numeric(df["salary_mid_inr_month"], errors="coerce")}).dropna(subset=["salary_month"])
    grouped = temp.groupby(["role_family", "seniority"])["salary_month"].agg(sample_size="count", p25=lambda x: x.quantile(.25), median="median", p75=lambda x: x.quantile(.75)).reset_index().sort_values("sample_size", ascending=False)
    return {"status": "available", "records": int(len(df)), "sample_size": int(len(values)), "median_inr_month": float(values.median()) if len(values) else None, "p25_inr_month": float(values.quantile(.25)) if len(values) else None, "p75_inr_month": float(values.quantile(.75)) if len(values) else None, "currency": "INR", "period": "month", "conversion_note": "Fliar source confirms annual INR pay; monthly equivalents are annual values divided by 12.", "date_start": months.min() if len(months) else None, "date_end": months.max() if len(months) else None, "items": records(grouped)}

@lru_cache(maxsize=1)
def career_data():
    path=DATA/'future_outlook.json'
    if not path.exists(): return {}
    return json.loads(path.read_text(encoding='utf-8'))

@app.get('/api/future-outlook')
def future_outlook():
    return career_data() or {'status':'awaiting_data','message':'Run app/build_forecasts.py'}

@app.get('/api/roles')
def roles():
    return {'items':career_data().get('roles',[])}

@app.get('/api/roles/{role_id}')
def role_detail(role_id: str):
    found=next((r for r in career_data().get('roles',[]) if r['id']==role_id),None)
    if not found: raise HTTPException(status_code=404,detail='Role not found')
    return found

@lru_cache(maxsize=1)
def retriever():
    docs_path=DATA/'career_knowledge.json'
    if not docs_path.exists(): return None
    from collections import Counter
    docs=json.loads(docs_path.read_text(encoding='utf-8'))
    tokens=[Counter(re.findall(r"[a-z0-9+#.]+",d['text'].casefold())) for d in docs]
    return docs,tokens

@app.get('/api/career-guide')
def career_guide(query: str = Query(min_length=3,max_length=500)):
    index=retriever()
    if not index: return {'status':'awaiting_data','answer':'Career knowledge base is not built yet.','sources':[]}
    from collections import Counter
    docs,token_docs=index
    q=Counter(re.findall(r"[a-z0-9+#.]+",query.casefold()))
    # Local extractive TF-IDF-style retrieval: inverse document frequency weights
    # query terms and cosine normalization ranks only supplied knowledge chunks.
    n=max(1,len(token_docs)); df={term:sum(term in doc for doc in token_docs) for term in q}
    qweights={term:count*(1+__import__('math').log((n+1)/(df.get(term,0)+1))) for term,count in q.items()}
    qnorm=__import__('math').sqrt(sum(x*x for x in qweights.values())) or 1
    scores=[]
    for doc in token_docs:
        weights={term:count*(1+__import__('math').log((n+1)/(sum(term in d for d in token_docs)+1))) for term,count in doc.items()}
        norm=__import__('math').sqrt(sum(x*x for x in weights.values())) or 1
        scores.append(sum(qweights.get(term,0)*weight for term,weight in weights.items())/(qnorm*norm))
    top=sorted(range(len(scores)),key=lambda i:scores[i],reverse=True)[:3]
    sources=[]
    for i in top:
        if scores[i] <= 0: continue
        d=docs[int(i)]; role=next((r for r in career_data().get('roles',[]) if r['id']==d['doc_id']),{})
        sources.append({'role_id':d['doc_id'],'title':d['title'],'relevance':round(float(scores[i]),3),'skills':role.get('skills',[]),'syllabus':role.get('modules',[]),'source':d['source'],'source_url':d['source_url']})
    if not sources: return {'status':'no_match','answer':'No close role guide was found. Try a job title or skill present in the supplied job data.','sources':[],'job_evidence':[],'method':'Local extractive retrieval; no matching evidence.'}
    titles=', '.join(s['title'] for s in sources)
    answer=f"The closest India role guides for “{query}” are {titles}. Review their skills and syllabus below. Salary figures are sample-based scenarios, not promises."
    # Supplement the role guide retrieval with original JD text when the supplied
    # archive provides it. Skill-demand counts remain database-derived elsewhere.
    job_evidence=[]
    jobs=load('demand')
    jd_col=next((c for c in ('job_description','description','jd_text') if c in jobs),None)
    if jd_col and not jobs.empty:
        terms=list(dict.fromkeys(re.findall(r"[a-z0-9+#.]{3,}",query.casefold())))[:8]
        pattern='|'.join(re.escape(t) for t in terms)
        descriptions=jobs[jd_col].fillna('').astype(str)
        candidates=jobs[descriptions.str.contains(pattern,case=False,regex=True,na=False)].copy() if pattern else jobs.iloc[0:0]
        if not candidates.empty:
            candidates['_match']=descriptions.loc[candidates.index].str.casefold().apply(lambda d:sum(t in d for t in terms))
            for _,row in candidates.sort_values('_match',ascending=False).head(3).iterrows():
                raw=str(row.get(jd_col) or '').strip()
                if raw:
                    job_evidence.append({'excerpt':raw[:700], 'filename':row.get('source_dataset') or 'data/job_postings.csv', 'record_id':row.get('posting_id'), 'source':row.get('source'), 'url':row.get('source_url')})
    method='Local extractive retrieval over supplied role guides and matching job description text; no external service is called.'
    if job_evidence: answer += ' Matching job description excerpts are included below with record citations.'
    else: answer += ' No relevant job description excerpt was found in the supplied records; the role guide is the available reference.'
    return json_safe({'status':'available','method':method,'answer':answer,'sources':sources,'job_evidence':job_evidence,'generation':'local','gemini_status':'local_only'})


@app.get("/api/career-evidence")
def career_evidence(query: str = Query(min_length=3, max_length=500)):
    from app.evidence_retrieval import retrieve_evidence
    try:
        return json_safe(retrieve_evidence(query))
    except Exception:
        raise HTTPException(status_code=503, detail="Evidence database unavailable")

from app.auth import router as auth_router
app.include_router(auth_router)
