"""Agent 5 - HR email discovery (requirement 5): cache -> API waterfall -> pattern generation."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
import re
import requests
from config import HUNTER_API_KEY
from memory import db

GENERIC = ["careers", "jobs", "hr", "recruiting", "talent", "hiring"]
BAD_DOMAINS = ("remoteok", "remotive", "adzuna", "greenhouse.io", "lever.co", "linkedin", "indeed")

def guess_domain(job):
    host = re.sub(r"^www\.", "", re.sub(r"^https?://", "", job.get("url", "")).split("/")[0])
    if host and not any(b in host for b in BAD_DOMAINS):
        return host
    slug = re.sub(r"[^a-z0-9]", "", job["company"].lower())
    return f"{slug}.com" if slug else None

def has_mx(domain: str):
    """True/False if DNS answers, None if we could not check (offline / no dnspython)."""
    try:
        import dns.resolver
        dns.resolver.resolve(domain, "MX", lifetime=4)
        return True
    except ImportError:
        return None
    except Exception as e:
        return False if type(e).__name__ in ("NXDOMAIN", "NoAnswer") else None

def hunter_lookup(domain, company):
    """Waterfall step 1. Add Apollo / Snov.io the same way: one function returning [(email, source)]."""
    if not HUNTER_API_KEY:
        return []
    try:
        r = requests.get("https://api.hunter.io/v2/domain-search",
                         params={"domain": domain, "api_key": HUNTER_API_KEY, "limit": 10,
                                 "department": "hr"}, timeout=15).json()
        return [(e["value"], "hunter") for e in r.get("data", {}).get("emails", [])
                if e.get("confidence", 0) >= 70]
    except Exception as e:
        print(f"[email_finder] hunter failed: {e}")
        return []

def pattern_candidates(domain):
    return [(f"{g}@{domain}", "pattern") for g in GENERIC]

def find_hr_email(job):
    """Returns the best (email, source) or None."""
    domain = guess_domain(job)
    if not domain:
        return None
    cached = db.cached_contacts(domain)
    if cached:
        return cached[0]["email"], "cache"
    found = hunter_lookup(domain, job["company"])
    if found:
        email, src = found[0]
        db.save_contact(domain, email, src, True)
        return email, src
    mx = has_mx(domain)
    if mx is False:
        print(f"[email_finder] {domain} has no mail server, skipping")
        return None
    email, src = pattern_candidates(domain)[0]
    db.save_contact(domain, email, src, mx is True)
    return email, src
