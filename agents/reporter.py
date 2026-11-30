"""Agent 7 - daily HTML summary report (requirement 8)."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
from datetime import datetime
from jinja2 import Environment, FileSystemLoader, select_autoescape
from config import BASE_DIR, REPORT_DIR, REPORT_TO, DRY_RUN
from agents import mailer
from memory import db

def build_and_send_report(state):
    env = Environment(loader=FileSystemLoader(BASE_DIR / "templates"), autoescape=select_autoescape())
    html = env.get_template("report.html").render(
        date=datetime.now().strftime("%d %b %Y"), dry_run=DRY_RUN,
        scraped=len(state.get("raw_jobs", [])), new=len(state.get("new_jobs", [])),
        matched=state.get("matched", []), applied=state.get("applied", []),
        emailed=state.get("emailed", []), totals=db.stats())
    path = REPORT_DIR / f"report_{datetime.now():%Y%m%d_%H%M}.html"
    path.write_text(html, encoding="utf-8")
    mailer.send_report(html, f"Job agent daily report - {datetime.now():%d %b}", REPORT_TO)
    print(f"[report] saved {path}")
    return str(path)
