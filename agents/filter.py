"""Agent 2 - Filter & dedupe (requirement 2): rule-based logic + hash-based tracking."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
import re
from memory import db

def _years_required(text):
    m = re.findall(r"(\d+)\s*\+?\s*(?:-\s*\d+\s*)?(?:years|yrs)", text.lower())
    return min(int(x) for x in m) if m else 0

def passes_rules(job, profile):
    title = job["title"].lower()
    text = f"{title} {job.get('description','')}".lower()
    if not job["title"] or not job["company"]:
        return False, "missing title/company"
    for kw in profile.get("exclude_keywords", []):
        if kw.lower() in text:
            return False, f"excluded keyword '{kw}'"
    if _years_required(text) > profile.get("max_experience_years", 99):
        return False, "requires too much experience"
    roles = profile.get("target_roles", [])
    skills = profile.get("skills", [])
    if not (any(r in text for r in roles) or sum(s in text for s in skills) >= 2):
        return False, "not relevant to target roles/skills"
    locs = [l.lower() for l in profile.get("locations", [])]
    loc = (job.get("location") or "").lower()
    if locs and loc:
        remote_job = "remote" in loc or "anywhere" in loc or "worldwide" in loc
        if not (any(l in loc for l in locs) or (remote_job and profile.get("remote_ok", True))):
            return False, f"location '{job['location']}' not wanted"
    return True, ""

def filter_and_dedupe(raw_jobs, profile):
    new_jobs, stats = [], {"dupes": 0, "rejected": 0}
    seen_this_run = set()
    for j in raw_jobs:
        j["hash"] = db.make_hash(j["title"], j["company"])
        if j["hash"] in seen_this_run or db.job_exists(j["hash"]):
            stats["dupes"] += 1
            continue
        seen_this_run.add(j["hash"])
        ok, why = passes_rules(j, profile)
        if not ok:
            stats["rejected"] += 1
            continue
        db.save_job(j)
        new_jobs.append(j)
    print(f"[filter] {len(new_jobs)} new | {stats['dupes']} duplicates | {stats['rejected']} rejected")
    return new_jobs
