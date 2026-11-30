"""Central configuration. Everything comes from .env so no secrets live in code."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"
OUTBOX_DIR = BASE_DIR / "outbox"
for d in (DATA_DIR, REPORT_DIR, OUTBOX_DIR):
    d.mkdir(exist_ok=True)

DB_PATH = os.getenv("DB_PATH", str(DATA_DIR / "agent.db"))
PROFILE_PATH = os.getenv("PROFILE_PATH", str(BASE_DIR / "profile.json"))
MODEL_PATH = str(DATA_DIR / "relevance_model.joblib")

def _bool(name, default):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
REPORT_TO = os.getenv("REPORT_TO", GMAIL_ADDRESS)

ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "")
HUNTER_API_KEY = os.getenv("HUNTER_API_KEY", "")

DRY_RUN = _bool("DRY_RUN", True)
MIN_SCORE = int(os.getenv("MIN_SCORE", 70))
AUTO_APPLY_SCORE = int(os.getenv("AUTO_APPLY_SCORE", 80))
MAX_EMAILS_PER_DAY = int(os.getenv("MAX_EMAILS_PER_DAY", 20))
EMAIL_DELAY_SECONDS = int(os.getenv("EMAIL_DELAY_SECONDS", 30))
LLM_TOP_N = int(os.getenv("LLM_TOP_N", 15))
DAILY_RUN_TIME = os.getenv("DAILY_RUN_TIME", "08:00")

# Portals where a simple Playwright form-fill is attempted. Everything else goes to cold email.
AUTO_APPLY_DOMAINS = ("boards.greenhouse.io", "job-boards.greenhouse.io", "jobs.lever.co")
