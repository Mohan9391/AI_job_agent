"""Model check: shows exactly which models this project is using and proves each one is alive.
Run:  python check_model.py     (or: python main.py --check)

Checks 1) Gemini (LLM for scoring + cold emails)  2) embedding model  3) ML relevance model
4) run mode (dry run / live). Nothing is sent anywhere."""
import os
import time
import joblib
from config import GEMINI_API_KEY, GEMINI_MODEL, MODEL_PATH, DRY_RUN
from agents import llm

OK, WARN, FAIL = "[ OK ]", "[WARN]", "[FAIL]"

def check_gemini():
    print("\n1) Gemini (LLM)")
    print(f"   configured model : {GEMINI_MODEL}")
    if not GEMINI_API_KEY:
        print(f"   {WARN} GEMINI_API_KEY is empty -> scoring uses embeddings only and emails use the fallback template")
        return False
    print(f"   {OK} API key found ({GEMINI_API_KEY[:4]}...{GEMINI_API_KEY[-3:]})")
    try:
        client = llm._get_client()
        try:
            names = [m.name.split("/")[-1] for m in client.models.list()]
            status = OK if GEMINI_MODEL in names else WARN
            print(f"   {status} model {'is' if status == OK else 'is NOT'} in your account's model list")
        except Exception:
            pass
        t = time.time()
        r = client.models.generate_content(model=GEMINI_MODEL, contents="Reply with the single word: pong")
        ms = int((time.time() - t) * 1000)
        served = getattr(r, "model_version", None) or GEMINI_MODEL
        print(f"   {OK} live call worked in {ms} ms, reply: {r.text.strip()[:40]!r}")
        print(f"   model that answered : {served}")
        data = llm.generate_json('Return ONLY JSON: {"score": 87, "reason": "test"}')
        print(f"   {OK if data else WARN} JSON mode {'parsed: ' + str(data) if data else 'failed (scoring will fall back)'}")
        return True
    except Exception as e:
        print(f"   {FAIL} Gemini call failed: {type(e).__name__}: {str(e)[:160]}")
        print("        Check the key, the model name in GEMINI_MODEL, and your internet connection.")
        return False

def check_embeddings():
    print("\n2) Embedding model (similarity pre-filter)")
    try:
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer("all-MiniLM-L6-v2")
        dim = m.get_sentence_embedding_dimension()
        print(f"   {OK} all-MiniLM-L6-v2 loaded ({dim}-dim vectors)")
        return True
    except Exception as e:
        print(f"   {WARN} not available ({type(e).__name__}) -> keyword-overlap fallback is used")
        print("        Fix: pip install sentence-transformers (first run downloads ~90 MB)")
        return False

def check_classifier():
    print("\n3) ML relevance model (learns from your dashboard feedback)")
    if os.path.exists(MODEL_PATH):
        model = joblib.load(MODEL_PATH)
        print(f"   {OK} trained model loaded: {' -> '.join(type(s[1]).__name__ for s in model.steps)}")
    else:
        print(f"   {WARN} no trained model yet. Give 10+ thumbs in the dashboard, then: python main.py --train")

def main():
    print("=" * 56)
    print(" Job agent: model check")
    print("=" * 56)
    g = check_gemini()
    e = check_embeddings()
    check_classifier()
    print("\n4) Run mode")
    print(f"   {'DRY RUN: nothing is emailed or submitted' if DRY_RUN else 'LIVE: real emails and applications will be sent'}")
    print("\nSummary")
    print(f"   Scoring   : {'Gemini on top-N + ' if g else ''}{'sentence embeddings' if e else 'keyword overlap'}")
    print(f"   Cold email: {'written by ' + GEMINI_MODEL if g else 'fallback template (no LLM)'}")

if __name__ == "__main__":
    main()
