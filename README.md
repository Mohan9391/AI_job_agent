# Autonomous AI Job Application Agent

Multi-agent pipeline built with LangGraph, Gemini, Playwright, SQLite, APScheduler and Flask.

```
scrape -> filter/dedupe -> score (embeddings + Gemini + ML) -> route
            route -> portal auto-apply (Greenhouse/Lever)  -> (on failure) cold email
            route -> find HR email -> Gemini writes email -> Gmail SMTP
            -> save memory -> HTML report -> Flask dashboard
```

## Setup

Windows (PowerShell in VS Code):
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements-lite.txt     # small and fast; use requirements.txt for the full install with PyTorch
python check_setup.py
python main.py --demo
copy .env.example .env                    # then fill in your keys
```
Mac / Linux:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-lite.txt
python check_setup.py
python main.py --demo
cp .env.example .env
```
Only for real portal applying and career-page scraping: `playwright install chromium`.
Do not type `source ...` on Windows, it only exists on Mac / Linux.

1. Edit `profile.json` (your skills, roles, locations) and put your `resume.pdf` next to it.
2. Get a Gemini key at https://aistudio.google.com and a Gmail App Password (Google Account > Security > 2-Step Verification > App passwords).

## Run
| Command | What it does |
|---|---|
| `python main.py --demo` | Sample jobs, no network or keys needed. Check `outbox/` and `reports/` |
| `python main.py --once` | One real run (still dry run unless `DRY_RUN=false`) |
| `python main.py --schedule` | Daily run at `DAILY_RUN_TIME` plus dashboard at http://127.0.0.1:5000 |
| `python main.py --dashboard` | Dashboard only |
| `python check_model.py` | Shows which models are running (Gemini, embeddings, ML) and tests each with a live call |
| `python main.py --train` | Retrain the ML relevance model from your dashboard feedback |

## Requirement map
1 scraper.py | 2 filter.py + memory/db.py (hash) | 3 scorer.py + classifier.py | 4 applier.py | 5 email_finder.py |
6 email_writer.py + mailer.py | 7 memory/db.py | 8 main.py (APScheduler) + reporter.py | 9 dashboard/

## Safety defaults
- `DRY_RUN=true` by default: emails are written to `outbox/`, applications are filled but not submitted.
- Daily email cap, delay between sends, one email per company ever, auto-apply only above `AUTO_APPLY_SCORE`.
- Read the drafts in `outbox/` before switching to `DRY_RUN=false`.
- Stick to public APIs and career pages. LinkedIn/Indeed forbid automated scraping and applying.

## Known limits (good for your report's "future work")
- Portal form selectors change often, so tune `applier.py` per portal.
- Pattern-generated addresses (careers@, hr@) are guesses; only Hunter results are verified.
- Add Apollo/Snov.io in `email_finder.py` by writing one more function with the same return shape.

## Troubleshooting: `ModuleNotFoundError: No module named 'memory'` (or 'config', 'agents')
- Open the **job_agent** folder itself in VS Code (File > Open Folder), not its parent folder.
- Run the project through `main.py` (`python main.py --demo`) or the Run and Debug panel (F5) which has ready configs
  in `.vscode/launch.json`. Every file also runs on its own now, e.g. `python memory/db.py` tests the SQL memory.
- Keep the folder structure exactly as in the zip: `memory/` and `agents/` must sit next to `main.py`
  and each contain `__init__.py`. Do not copy single files out of the folders.
- Pick the right interpreter: Ctrl+Shift+P > "Python: Select Interpreter" > the `venv` where you ran `pip install -r requirements.txt`.
