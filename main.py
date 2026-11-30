"""Entry point.
  python main.py --demo         one run on built-in sample jobs (works offline, no keys needed)
  python main.py --once         one real run now
  python main.py --schedule     run every day at DAILY_RUN_TIME and keep the dashboard up
  python main.py --dashboard    dashboard only
  python main.py --check        show which models are running and test them
  python main.py --train        retrain the relevance model from your dashboard feedback
"""
import argparse
import json
import threading
from config import PROFILE_PATH, DRY_RUN, DAILY_RUN_TIME
from memory import db

def load_profile():
    with open(PROFILE_PATH, encoding="utf-8") as f:
        return json.load(f)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--schedule", action="store_true")
    ap.add_argument("--dashboard", action="store_true")
    ap.add_argument("--train", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    db.init_db()
    print(f"Mode: {'DRY RUN (nothing is sent)' if DRY_RUN else 'LIVE'}")

    if args.check:
        import check_model
        check_model.main()
    elif args.train:
        from agents import classifier
        classifier.train()
    elif args.dashboard:
        from dashboard.app import run
        run()
    elif args.demo or args.once:
        from graph import run_pipeline
        run_pipeline(load_profile(), demo=args.demo)
    elif args.schedule:
        from apscheduler.schedulers.background import BackgroundScheduler
        from graph import run_pipeline
        from dashboard.app import run
        hh, mm = DAILY_RUN_TIME.split(":")
        sched = BackgroundScheduler()
        sched.add_job(lambda: run_pipeline(load_profile()), "cron", hour=int(hh), minute=int(mm))
        sched.start()
        print(f"Scheduled daily at {DAILY_RUN_TIME}. Dashboard: http://127.0.0.1:5000")
        run()
    else:
        ap.print_help()

if __name__ == "__main__":
    main()
