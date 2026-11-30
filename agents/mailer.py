"""Agent 6b - Gmail SMTP delivery with a daily cap, delay and dry-run (requirement 6)."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
import re
import time
import smtplib
from email.message import EmailMessage
from config import (GMAIL_ADDRESS, GMAIL_APP_PASSWORD, DRY_RUN, MAX_EMAILS_PER_DAY,
                    EMAIL_DELAY_SECONDS, OUTBOX_DIR, BASE_DIR)
from memory import db

def send_cold_email(job, to_addr, subject, body, profile, force_dry_run=False):
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = GMAIL_ADDRESS, to_addr, subject
    if html:
        msg.set_content("Open this email in an HTML-capable client.")
        msg.add_alternative(body, subtype="html")
    else:
        msg.set_content(body)
    if attachment and attachment.exists():
        msg.add_attachment(attachment.read_bytes(), maintype="application", subtype="pdf",
                           filename=attachment.name)
    return msg

def _smtp_send(msg):
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
        s.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        s.send_message(msg)

def send_cold_email(job, to_addr, subject, body, profile):
    """Returns the status string stored in memory: sent / dry_run / skipped_* / failed."""
    if db.already_emailed_addr(to_addr) or db.already_emailed_company(job["company"]):
        return "skipped_duplicate"
    if not DRY_RUN and db.emails_sent_today() >= MAX_EMAILS_PER_DAY:
        return "skipped_daily_cap"
    if DRY_RUN:
        name = re.sub(r"[^a-z0-9]+", "_", f"{job['company']}_{job['title']}".lower())
        (OUTBOX_DIR / f"{name}.txt").write_text(f"To: {to_addr}\nSubject: {subject}\n\n{body}\n")
        db.log_email(job["hash"], job["company"], to_addr, subject, body, "dry_run")
        return "dry_run"
    try:
        _smtp_send(_build(to_addr, subject, body, BASE_DIR / profile.get("resume_path", "resume.pdf")))
        db.log_email(job["hash"], job["company"], to_addr, subject, body, "sent")
        time.sleep(EMAIL_DELAY_SECONDS)
        return "sent"
    except Exception as e:
        db.log_email(job["hash"], job["company"], to_addr, subject, body, "failed", str(e))
        return "failed"

def send_report(html, subject, to_addr):
    if DRY_RUN or not GMAIL_APP_PASSWORD:
        print("[mailer] report not emailed (dry run or no credentials); saved to reports/")
        return False
    try:
        _smtp_send(_build(to_addr, subject, html, html=True))
        return True
    except Exception as e:
        print(f"[mailer] report failed: {e}")
        return False
