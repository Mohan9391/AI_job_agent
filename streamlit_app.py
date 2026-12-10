"""Agent 9 - real-time Flask dashboard (requirement 9)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from flask import Flask, render_template, jsonify, request, redirect, url_for
from memory import db
from agents import classifier

app = Flask(__name__, template_folder=str(Path(__file__).resolve().parent / "dashboard" / "templates"))
db.init_db()

@app.route("/")
def index():
    min_score = request.args.get("min_score", type=float)
    return render_template("dashboard.html", stats=db.stats(),
                           jobs=db.get_jobs(min_score=min_score), emails=db.get_emails(50),
                           runs=db.get_runs(), min_score=min_score or 0)

@app.route("/api/state")
def api_state():
    """Polled by the page every 10s so the numbers stay live while the agent runs."""
    return jsonify(stats=db.stats(), runs=db.get_runs(5), emails=db.get_emails(10))

@app.route("/feedback/<job_hash>/<int:label>", methods=["POST"])
def feedback(job_hash, label):
    db.set_feedback(job_hash, 1 if label else 0)
    return redirect(request.referrer or url_for("index"))

@app.route("/train", methods=["POST"])
def train():
    classifier.train()
    return redirect(url_for("index"))

def run(port=5000):
    app.run(host="127.0.0.1", port=port, debug=False)

if __name__ == "__main__":
    run()
