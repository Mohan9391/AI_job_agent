"""Checks the folder layout and import lines. Run:  python check_setup.py
Use it when you see ImportError / ModuleNotFoundError about memory, db, config or agents."""
import re
import sys
import importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AGENTS = ["scraper", "filter", "scorer", "classifier", "llm", "applier",
          "email_finder", "email_writer", "mailer", "reporter"]
EXPECTED = (["main.py", "config.py", "graph.py", "check_model.py", "profile.json", "requirements.txt",
             "memory/__init__.py", "memory/db.py", "agents/__init__.py", "dashboard/__init__.py",
             "dashboard/app.py", "dashboard/templates/dashboard.html", "templates/report.html"]
            + [f"agents/{a}.py" for a in AGENTS])
SKIP = {"venv", ".venv", "env", "site-packages", "__pycache__", "data", "outbox", "reports", ".git"}
problems = []

def say(ok, msg):
    print(("[ OK ] " if ok else "[FAIL] ") + msg)
    if not ok:
        problems.append(msg)

print(f"Project folder: {ROOT}\n")
print("1) Required files")
missing = [f for f in EXPECTED if not (ROOT / f).exists()]
say(not missing, "all required files present" if not missing else "missing: " + ", ".join(missing))

print("\n2) Files in the wrong place")
stray = [f"{n}.py" for n in ["db"] + AGENTS if (ROOT / f"{n}.py").exists()]
for s in stray:
    where = "memory/" if s == "db.py" else "agents/"
    say(False, f"{s} is in the project root; it belongs in {where}{s}")
if not stray:
    say(True, "no stray module files in the root")

print("\n3) Wrong import lines")
pat_top = re.compile(r"^\s*(?:from|import)\s+(db|" + "|".join(AGENTS) + r")\b")
pat_rev = re.compile(r"^\s*from\s+\w+\s+import\s+(memory|agents)\b")
bad = 0
for f in ROOT.rglob("*.py"):
    if f.name == "check_setup.py" or SKIP & set(f.relative_to(ROOT).parts):
        continue
    for n, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        m = pat_top.match(line)
        r = pat_rev.match(line)
        if m:
            mod = m.group(1)
            fix = "from memory import db" if mod == "db" else f"from agents import {mod}"
            say(False, f"{f.relative_to(ROOT)}:{n}  '{line.strip()}'  ->  change to: {fix}")
            bad += 1
        elif r:
            say(False, f"{f.relative_to(ROOT)}:{n}  '{line.strip()}'  is backwards  ->  e.g. 'from memory import db'")
            bad += 1
if not bad:
    say(True, "all imports use the correct form")

print("\n4) Import test")
sys.path.insert(0, str(ROOT))
local = {"config", "memory", "agents", "dashboard", "graph", "db"}
for mod in ["config", "memory.db"] + [f"agents.{a}" for a in AGENTS] + ["graph", "dashboard.app"]:
    try:
        importlib.import_module(mod)
        say(True, f"import {mod}")
    except ModuleNotFoundError as e:
        if (e.name or "").split(".")[0] in local:
            say(False, f"import {mod}: cannot find local module '{e.name}' (check folders in step 1 and 2)")
        else:
            say(False, f"import {mod}: package '{e.name}' not installed -> pip install -r requirements.txt")
    except Exception as e:
        say(False, f"import {mod}: {type(e).__name__}: {e}")

print("\n" + ("Everything looks correct. Run: python main.py --demo" if not problems
              else f"{len(problems)} problem(s) found. Fix the [FAIL] lines above, then run this again."))
