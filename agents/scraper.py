"""Agent 1 - Scraper (requirement 1). Public APIs first (stable, ToS-friendly),
Playwright for company career pages. Every scraper returns the same job dict shape."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
import re
import requests
from config import ADZUNA_APP_ID, ADZUNA_APP_KEY

HEADERS = {"User-Agent": "Mozilla/5.0 (job-agent student project)"}
TIMEOUT = 20

def _clean(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).strip()

def scrape_remoteok(queries):
    out = []
    try:
        data = requests.get("https://remoteok.com/api", headers=HEADERS, timeout=TIMEOUT).json()[1:]
    except Exception as e:
        print(f"[scraper] remoteok failed: {e}")
        return out
    q = [s.lower() for s in queries]
    for j in data:
        text = f"{j.get('position','')} {' '.join(j.get('tags', []))}".lower()
        if q and not any(w in text for w in q):
            continue
        out.append({"title": j.get("position", ""), "company": j.get("company", ""),
                    "location": j.get("location") or "Remote", "url": j.get("url", ""),
                    "description": _clean(j.get("description", "")), "source": "remoteok"})
    return out

def scrape_remotive(queries):
    out = []
    for q in queries:
        try:
            r = requests.get("https://remotive.com/api/remote-jobs", params={"search": q, "limit": 50},
                             headers=HEADERS, timeout=TIMEOUT).json()
        except Exception as e:
            print(f"[scraper] remotive '{q}' failed: {e}")
            continue
        for j in r.get("jobs", []):
            out.append({"title": j.get("title", ""), "company": j.get("company_name", ""),
                        "location": j.get("candidate_required_location") or "Remote",
                        "url": j.get("url", ""), "description": _clean(j.get("description", "")),
                        "source": "remotive"})
    return out

def scrape_adzuna(queries, country="in"):
    out = []
    if not (ADZUNA_APP_ID and ADZUNA_APP_KEY):
        return out
    for q in queries:
        try:
            r = requests.get(f"https://api.adzuna.com/v1/api/jobs/{country}/search/1",
                             params={"app_id": ADZUNA_APP_ID, "app_key": ADZUNA_APP_KEY,
                                     "what": q, "results_per_page": 50, "max_days_old": 3},
                             timeout=TIMEOUT).json()
        except Exception as e:
            print(f"[scraper] adzuna '{q}' failed: {e}")
            continue
        for j in r.get("results", []):
            out.append({"title": j.get("title", ""), "company": (j.get("company") or {}).get("display_name", ""),
                        "location": (j.get("location") or {}).get("display_name", ""),
                        "url": j.get("redirect_url", ""), "description": _clean(j.get("description", "")),
                        "source": "adzuna"})
    return out

def scrape_career_page(url, company):
    """Playwright example for JS-rendered career pages. Selectors differ per site -
    adapt `a` filtering below for each company you target."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[scraper] playwright not installed, skipping career page")
        return []
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page()
        page.goto(url, timeout=30000)
        page.wait_for_load_state("networkidle")
        for a in page.query_selector_all("a"):
            t = (a.inner_text() or "").strip()
            href = a.get_attribute("href") or ""
            if t and any(k in t.lower() for k in ("engineer", "developer", "scientist", "analyst")):
                out.append({"title": t, "company": company, "location": "", "url": href,
                            "description": "", "source": "career_page"})
        b.close()
    return out

DEMO_JOBS = [
    {"title": "Machine Learning Engineer", "company": "Acme AI", "location": "Remote - India",
     "url": "https://boards.greenhouse.io/acmeai/jobs/1", "source": "demo",
     "description": "Build NLP and LLM pipelines in Python. PyTorch, scikit-learn, SQL. 0-2 years experience. Agentic systems a plus."},
    {"title": "Python Developer", "company": "Northwind Labs", "location": "Hyderabad, India",
     "url": "https://northwindlabs.io/careers/py-dev", "source": "demo",
     "description": "Flask APIs, SQL, pandas, scheduled data jobs. Freshers welcome."},
    {"title": "Senior Machine Learning Engineer", "company": "BigCorp", "location": "Bangalore",
     "url": "https://bigcorp.com/jobs/9", "source": "demo",
     "description": "8+ years experience leading ML teams."},
    {"title": "Data Scientist", "company": "Globex", "location": "Remote",
     "url": "https://jobs.lever.co/globex/abc", "source": "demo",
     "description": "Machine learning, deep learning, python, pandas, NLP embeddings. 1-2 years."},
    {"title": "Sales Executive", "company": "Initech", "location": "Mumbai",
     "url": "https://initech.com/jobs/2", "source": "demo",
     "description": "Cold calling and B2B sales."},
    {"title": "Machine Learning Engineer", "company": "Acme AI", "location": "Remote",
     "url": "https://acmeai.com/dup", "source": "demo",
     "description": "Duplicate of the first listing posted on another portal."},
    {"title": "NLP Engineer", "company": "Lumen Labs", "location": "Remote",
     "url": "https://lumenlabs.ai/careers/nlp", "source": "demo",
     "description": "LLM fine-tuning, python, pytorch, nlp, embeddings. 0-2 years. Agentic workflows with LangGraph."},
    {"title": "AI Engineer", "company": "Orbit Systems", "location": "Bangalore, India",
     "url": "https://orbitsystems.in/jobs/ai-eng", "source": "demo",
     "description": "Build LLM apps, python, flask, sql, machine learning. 1-2 years."},
    {"title": "Data Analyst", "company": "Zenith Retail", "location": "Hyderabad, India",
     "url": "https://zenithretail.com/jobs/da", "source": "demo",
     "description": "Dashboards and reporting with Excel and SQL, some python. 1 year."},
]

def run_scrapers(profile, demo=False):
    if demo:
        print(f"[scraper] demo mode: {len(DEMO_JOBS)} sample listings")
        return [dict(j) for j in DEMO_JOBS]
    queries = profile.get("search_queries", [])
    jobs = scrape_remoteok(queries) + scrape_remotive(queries) + scrape_adzuna(queries)
    print(f"[scraper] collected {len(jobs)} raw listings")
    return jobs
