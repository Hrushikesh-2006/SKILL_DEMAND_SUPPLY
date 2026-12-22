"""Evidence readiness checks for labour-market modules.

The API never infers real workforce shortages from job-posting counts alone.
Each capability reports its prerequisites and currently available inputs.
"""
from __future__ import annotations

from pathlib import Path
import json

DATASETS = {
    "job_postings": "job_postings.csv",
    "worker_supply": "worker_supply.csv",
    "training_supply": "training_supply.csv",
    "salary_samples": "posted_salary_samples.csv",
    "internships": "internships.csv",
    "nco_nsqf_crosswalk": "nco_nsqf_crosswalk.csv",
    "district_crosswalk": "district_crosswalk.csv",
    "monthly_demand_series": "monthly_role_demand.csv",
    "regional_training": "pmkvy.csv",
    "career_index": "career_manifest.json",
    "official_sources": "official.json",
    "verified_knowledge": "verified_knowledge_manifest.json",
}

CAPABILITIES = {
    "role_explorer": {
        "requires": ["job_postings"],
        "description": "Explore records in the supplied job-posting sample; not national vacancy totals.",
    },
    "salary_comparison": {
        "requires": ["salary_samples"],
        "description": "Compare disclosed salary observations only when units and sample sizes permit.",
    },
    "internship_explorer": {
        "requires": ["internships"],
        "description": "Explore internships as a separate sample from jobs.",
    },
    "district_skill_gap": {
        "requires": ["job_postings", "worker_supply", "training_supply", "district_crosswalk", "nco_nsqf_crosswalk"],
        "description": "Demand and supply measures need aligned occupation, geography, period and denominators.",
    },
    "demand_forecasting": {
        "requires": ["monthly_demand_series"],
        "description": "Requires validated, comparable dated observations and out-of-time evaluation before prediction.",
    },
    "career_search": {
        "requires": ["career_index"],
        "description": "Local indexed records and curriculum excerpts. Check source-specific provenance.",
    },
    "regional_indicators": {
        "requires": ["regional_training", "official_sources"],
        "description": "PMKVY and PLFS context with distinct populations and units.",
    },
    "grounded_rag": {
        "requires": ["verified_knowledge"],
        "description": "Requires a verified, attributable knowledge corpus; a role-guide search is not standards-grounded RAG.",
    },
}


def _is_available(data_dir: Path, key: str) -> bool:
    path = data_dir / DATASETS[key]
    if not path.is_file() or path.stat().st_size == 0:
        return False
    if path.suffix == ".json":
        try:
            obj = json.loads(path.read_text(encoding="utf-8-sig"))
            return bool(obj)
        except (ValueError, OSError, UnicodeError):
            return False
    try:
        with path.open("r", encoding="utf-8-sig") as stream:
            return bool(stream.readline().strip() and stream.readline().strip())
    except (OSError, UnicodeError):
        return False


def evidence_readiness(data_dir: Path) -> dict:
    """Return input-presence checks, never claims of data validity or model performance."""
    inputs = {key: {"file": filename, "present_nonempty": _is_available(data_dir, key)}
              for key, filename in DATASETS.items()}
    capabilities = {}
    for name, spec in CAPABILITIES.items():
        missing = [key for key in spec["requires"] if not inputs[key]["present_nonempty"]]
        capabilities[name] = {
            "status": "needs_data" if missing else "inputs_present_unvalidated",
            "missing_inputs": missing,
            "description": spec["description"],
        }
    return {
        "status": "input_inventory_only",
        "note": "File presence does not establish quality, comparability, permission to use, statistical representativeness, or model readiness.",
        "inputs": inputs,
        "capabilities": capabilities,
    }
