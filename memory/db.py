"""Cross-session memory (requirement 7). Every job, email and application lives here,
and every agent checks it before acting so nothing is done twice across daily runs."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
import re
import sqlite3
import hashlib
from datetime import datetime, date
from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    hash TEXT PRIMARY KEY,
    title TEXT, company TEXT, location TEXT, url TEXT, description TEXT, source TEXT,
    score REAL, reason TEXT, status TEXT DEFAULT 'new',
    action TEXT, feedback INTEGER, found_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS emails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_hash TEXT, company TEXT, to_addr TEXT, subject TEXT, body TEXT,
    status TEXT, error TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS contacts (
    domain TEXT, email TEXT, source TEXT, verified INTEGER, found_at TEXT,
    PRIMARY KEY (domain, email)
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT, finished_at TEXT, scraped INTEGER, new_jobs INTEGER,
    matched INTEGER, applied INTEGER, emailed INTEGER, notes TEXT
);
"""

def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with conn() as c:
        c.executescript(SCHEMA)

def now():
    return datetime.now().isoformat(timespec="seconds")

def make_hash(title: str, company: str) -> str:
    """Hash of normalised title+company. Same role on two portals = same hash."""
    norm = lambda s: re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
    return hashlib.sha256(f"{norm(title)}|{norm(company)}".encode()).hexdigest()[:20]

def job_exists(h: str) -> bool:
    with conn() as c:
        return c.execute("SELECT 1 FROM jobs WHERE hash=?", (h,)).fetchone() is not None

def save_job(job: dict) -> bool:
    """Insert a job. Returns False if it was already known."""
    h = job["hash"]
    with conn() as c:
        if c.execute("SELECT 1 FROM jobs WHERE hash=?", (h,)).fetchone():
            return False
        c.execute(
            "INSERT INTO jobs (hash,title,company,location,url,description,source,status,found_at,updated_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (h, job["title"], job["company"], job.get("location", ""), job.get("url", ""),
             job.get("description", ""), job.get("source", ""), "new", now(), now()))
    return True

def update_job(h: str, **fields):
    if not fields:
        return
    fields["updated_at"] = now()
    cols = ", ".join(f"{k}=?" for k in fields)
    with conn() as c:
        c.execute(f"UPDATE jobs SET {cols} WHERE hash=?", (*fields.values(), h))

def get_jobs(status=None, min_score=None, limit=300):
    q, args = "SELECT * FROM jobs WHERE 1=1", []
    if status:
        q += " AND status=?"; args.append(status)
    if min_score is not None:
        q += " AND score>=?"; args.append(min_score)
    q += " ORDER BY COALESCE(score,-1) DESC, found_at DESC LIMIT ?"
    args.append(limit)
    with conn() as c:
        return [dict(r) for r in c.execute(q, args)]

def set_feedback(h: str, label: int):
    update_job(h, feedback=label)

def labeled_jobs():
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM jobs WHERE feedback IS NOT NULL")]

# ---------- email memory ----------
def already_emailed_company(company: str) -> bool:
    with conn() as c:
        return c.execute("SELECT 1 FROM emails WHERE company=? AND status IN ('sent','dry_run')",
                         (company,)).fetchone() is not None

def already_emailed_addr(addr: str) -> bool:
    with conn() as c:
        return c.execute("SELECT 1 FROM emails WHERE to_addr=? AND status IN ('sent','dry_run')",
                         (addr,)).fetchone() is not None

def log_email(job_hash, company, to_addr, subject, body, status, error=""):
    with conn() as c:
        c.execute("INSERT INTO emails (job_hash,company,to_addr,subject,body,status,error,created_at)"
                  " VALUES (?,?,?,?,?,?,?,?)",
                  (job_hash, company, to_addr, subject, body, status, error, now()))

def emails_sent_today() -> int:
    with conn() as c:
        return c.execute("SELECT COUNT(*) FROM emails WHERE status='sent' AND created_at LIKE ?",
                         (date.today().isoformat() + "%",)).fetchone()[0]

def get_emails(limit=200):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM emails ORDER BY id DESC LIMIT ?", (limit,))]

def cached_contacts(domain: str):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM contacts WHERE domain=? ORDER BY verified DESC", (domain,))]

def save_contact(domain, email, source, verified):
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO contacts VALUES (?,?,?,?,?)",
                  (domain, email, source, int(verified), now()))

# ---------- runs / stats ----------
def start_run() -> int:
    with conn() as c:
        cur = c.execute("INSERT INTO runs (started_at) VALUES (?)", (now(),))
        return cur.lastrowid

def finish_run(run_id, **f):
    f["finished_at"] = now()
    cols = ", ".join(f"{k}=?" for k in f)
    with conn() as c:
        c.execute(f"UPDATE runs SET {cols} WHERE id=?", (*f.values(), run_id))

def get_runs(limit=15):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,))]

def stats() -> dict:
    with conn() as c:
        one = lambda q, *a: c.execute(q, a).fetchone()[0]
        return {
            "total_jobs": one("SELECT COUNT(*) FROM jobs"),
            "scored": one("SELECT COUNT(*) FROM jobs WHERE score IS NOT NULL"),
            "strong_matches": one("SELECT COUNT(*) FROM jobs WHERE score>=?", 70),
            "applied": one("SELECT COUNT(*) FROM jobs WHERE status IN ('applied','apply_dry_run')"),
            "emails_sent": one("SELECT COUNT(*) FROM emails WHERE status='sent'"),
            "emails_drafted": one("SELECT COUNT(*) FROM emails WHERE status='dry_run'"),
            "emails_failed": one("SELECT COUNT(*) FROM emails WHERE status='failed'"),
        }


if __name__ == "__main__":
    # Run this file directly to check the SQL memory works on your machine.
    init_db()
    print(f"Memory database OK: {DB_PATH}")
    with conn() as c:
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    print("Tables:", ", ".join(tables))
    print("Stats:", stats())
