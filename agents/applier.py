"""Agent 4 - Auto-applier (requirement 4). Best-effort Playwright form filling for Greenhouse/Lever
style portals. Portal HTML changes often, so treat this as a template to tune per portal.
In DRY_RUN it fills the form, takes a screenshot, and does NOT click submit."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
from urllib.parse import urlparse
from config import AUTO_APPLY_DOMAINS, DRY_RUN, DATA_DIR, BASE_DIR

def supports_auto_apply(url: str) -> bool:
    return urlparse(url or "").netloc.lower() in AUTO_APPLY_DOMAINS

def _fill(page, selectors, value):
    for sel in selectors:
        el = page.query_selector(sel)
        if el and value:
            el.fill(value)
            return True
    return False

def apply_to_job(job, profile):
    """Returns 'applied', 'apply_dry_run' or 'apply_failed'."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[applier] playwright not installed")
        return "apply_failed"
    first, _, last = profile["name"].partition(" ")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(job["url"], timeout=45000)
            page.wait_for_load_state("networkidle")
            _fill(page, ["input[name='first_name']", "#first_name"], first)
            _fill(page, ["input[name='last_name']", "#last_name"], last or first)
            _fill(page, ["input[name='email']", "#email", "input[type='email']"], profile["email"])
            _fill(page, ["input[name='phone']", "#phone", "input[type='tel']"], profile.get("phone"))
            _fill(page, ["input[name='urls[LinkedIn]']"], profile.get("linkedin"))
            _fill(page, ["input[name='urls[GitHub]']"], profile.get("github"))
            resume = BASE_DIR / profile.get("resume_path", "resume.pdf")
            file_input = page.query_selector("input[type='file']")
            if file_input and resume.exists():
                file_input.set_input_files(str(resume))
            shot = DATA_DIR / f"apply_{job['hash']}.png"
            page.screenshot(path=str(shot), full_page=True)
            if DRY_RUN:
                browser.close()
                return "apply_dry_run"
            btn = page.query_selector("button[type='submit'], input[type='submit']")
            if not btn:
                browser.close()
                return "apply_failed"
            btn.click()
            page.wait_for_timeout(4000)
            browser.close()
            return "applied"
    except Exception as e:
        print(f"[applier] {job['company']}: {e}")
        return "apply_failed"
