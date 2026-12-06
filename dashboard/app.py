
"""Agent 9 - Real-time Flask Dashboard"""

import os
import sys
import logging
from pathlib import Path

# Get the main project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Add project root to Python path
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from flask import Flask, render_template, jsonify, request, redirect, url_for
from memory import db
from agents import classifier

# Flask configuration
app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "dashboard" / "templates")
)

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize database
db.init_db()
logger.info("Database initialized successfully")


@app.route("/")
def index():
    try:
        min_score = request.args.get("min_score", type=float)

        return render_template(
            "dashboard.html",
            stats=db.stats(),
            jobs=db.get_jobs(min_score=min_score),
            emails=db.get_emails(50),
            runs=db.get_runs(),
            min_score=min_score if min_score is not None else 0
        )

    except Exception:
        logger.exception("Dashboard loading failed")
        return "Dashboard loading failed. Check Render logs.", 500


@app.route("/api/state")
def api_state():
    try:
        return jsonify({
            "stats": db.stats(),
            "runs": db.get_runs(5),
            "emails": db.get_emails(10)
        })

    except Exception:
        logger.exception("API state loading failed")
        return jsonify({"error": "Unable to load dashboard data"}), 500


@app.route("/feedback/<job_hash>/<int:label>", methods=["POST"])
def feedback(job_hash, label):
    if label not in (0, 1):
        return "Invalid feedback label", 400

    try:
        db.set_feedback(job_hash, label)
        return redirect(request.referrer or url_for("index"))

    except Exception:
        logger.exception("Feedback update failed")
        return "Unable to save feedback", 500


@app.route("/train", methods=["POST"])
def train():
    try:
        classifier.train()
        return redirect(url_for("index"))

    except Exception:
        logger.exception("Classifier training failed")
        return "Training failed. Check Render logs.", 500


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "service": "Job Agent Dashboard"
    })


def run(port=None):
    port = int(port or os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    run()
