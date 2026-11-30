"""ML filtering (Day-to-day learning): a logistic-regression relevance model trained on the
thumbs-up/down you give jobs in the dashboard. Blends into the score once enough labels exist."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
import joblib
from config import MODEL_PATH
from memory import db

MIN_LABELS = 10

def _text(j):
    return f"{j.get('title','')} {j.get('company','')} {(j.get('description') or '')[:1500]}"

def train():
    rows = db.labeled_jobs()
    labels = [r["feedback"] for r in rows]
    if len(rows) < MIN_LABELS or len(set(labels)) < 2:
        print(f"[classifier] need >= {MIN_LABELS} labels with both classes (have {len(rows)})")
        return False
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    model = make_pipeline(TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1),
                          LogisticRegression(max_iter=1000, class_weight="balanced"))
    model.fit([_text(r) for r in rows], labels)
    joblib.dump(model, MODEL_PATH)
    print(f"[classifier] trained on {len(rows)} labelled jobs")
    return True

def predict(job):
    """Probability (0-1) that you'd like this job, or None if no model yet."""
    try:
        model = joblib.load(MODEL_PATH)
    except Exception:
        return None
    return float(model.predict_proba([_text(job)])[0][1])
