"""Agent 3 - Scorer & ranker (requirement 3).
Stage 1: embeddings similarity (cheap, runs on everything).
Stage 2: Gemini scores the top-N against the profile and explains why.
Stage 3: optional ML relevance model blends in your past feedback."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
from config import LLM_TOP_N
from memory import db
from agents import llm, classifier

_embedder = None

def _profile_text(p):
    return (f"{p.get('summary','')} Skills: {', '.join(p.get('skills', []))}. "
            f"Target roles: {', '.join(p.get('target_roles', []))}.")

def _keyword_sim(job, profile):
    text = f"{job['title']} {job.get('description','')}".lower()
    skills = profile.get("skills", [])
    hit = sum(s in text for s in skills) / max(len(skills), 1)
    role = 0.3 if any(r in job["title"].lower() for r in profile.get("target_roles", [])) else 0
    return min(1.0, hit * 2 + role)

def embedding_prefilter(jobs, profile):
    """Adds job['sim'] in 0-1. Falls back to keyword overlap if sentence-transformers is missing."""
    global _embedder
    try:
        import numpy as np
        if _embedder is None:
            from sentence_transformers import SentenceTransformer
            _embedder = SentenceTransformer("all-MiniLM-L6-v2")
        vecs = _embedder.encode([_profile_text(profile)] +
                                [f"{j['title']}. {j.get('description','')[:1000]}" for j in jobs],
                                normalize_embeddings=True)
        sims = vecs[1:] @ vecs[0]
        for j, s in zip(jobs, sims):
            j["sim"] = float(max(0.0, s))
    except Exception as e:
        print(f"[scorer] embeddings unavailable ({type(e).__name__}); using keyword overlap")
        for j in jobs:
            j["sim"] = _keyword_sim(j, profile)
    return jobs

def llm_score(job, profile):
    prompt = f"""You are a strict recruiter. Score how well this job fits the candidate.
Return ONLY JSON: {{"score": <0-100 integer>, "reason": "<max 25 words>"}}

CANDIDATE:
{_profile_text(profile)}
Max experience: {profile.get('max_experience_years')} years. Locations: {profile.get('locations')}.

JOB:
Title: {job['title']}
Company: {job['company']}
Location: {job.get('location')}
Description: {job.get('description','')[:2500]}"""
    data = llm.generate_json(prompt)
    if data and "score" in data:
        return float(data["score"]), str(data.get("reason", ""))
    return None, ""

def score_jobs(jobs, profile):
    if not jobs:
        return []
    embedding_prefilter(jobs, profile)
    jobs.sort(key=lambda j: j["sim"], reverse=True)
    for i, j in enumerate(jobs):
        base, reason = (None, "")
        if i < LLM_TOP_N:
            base, reason = llm_score(j, profile)
        if base is None:  # no Gemini key, or lower-ranked job: use embedding similarity
            base = round(j["sim"] * 100, 1)
            reason = reason or "similarity score (no LLM call)"
        ml = classifier.predict(j)
        final = round(0.8 * base + 0.2 * ml * 100, 1) if ml is not None else round(base, 1)
        j["score"], j["reason"] = final, reason
        db.update_job(j["hash"], score=final, reason=reason, status="scored")
    jobs.sort(key=lambda j: j["score"], reverse=True)
    print(f"[scorer] top: {[(j['title'], j['score']) for j in jobs[:3]]}")
    return jobs
