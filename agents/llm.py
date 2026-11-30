"""Thin Gemini wrapper. Returns None when no key is set so every caller can fall back."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
import json
import re
from config import GEMINI_API_KEY, GEMINI_MODEL

_client = None

def available() -> bool:
    return bool(GEMINI_API_KEY)

def _get_client():
    global _client
    if _client is None:
        from google import genai
        _client = genai.Client(api_key=GEMINI_API_KEY)
    return _client

def generate(prompt: str):
    if not available():
        return None
    try:
        r = _get_client().models.generate_content(model=GEMINI_MODEL, contents=prompt)
        return r.text
    except Exception as e:
        print(f"[llm] Gemini call failed: {e}")
        return None

def generate_json(prompt: str):
    text = generate(prompt)
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None
