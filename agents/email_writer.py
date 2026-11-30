"""Agent 6a - personalised cold email generation (requirement 6)."""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))  # lets this file run directly (VS Code Run button)
from agents import llm

def write_email(job, profile):
    prompt = f"""Write a short, human cold email (90-120 words) from a candidate to a recruiter.
Rules: no clichés like "I hope this finds you well", one concrete link between the candidate's
experience and the role, polite ask for a conversation, mention the resume is attached.
Return ONLY JSON: {{"subject": "...", "body": "..."}}

CANDIDATE: {profile['name']}. {profile.get('summary','')} Skills: {', '.join(profile.get('skills', [])[:10])}
ROLE: {job['title']} at {job['company']}
ROLE DETAILS: {job.get('description','')[:1500]}
WHY IT MATCHES: {job.get('reason','')}
Sign off with the candidate's name, LinkedIn ({profile.get('linkedin','')}) and GitHub ({profile.get('github','')})."""
    data = llm.generate_json(prompt)
    if data and data.get("subject") and data.get("body"):
        return data["subject"], data["body"]
    # Fallback template so the pipeline still works without a Gemini key
    subject = f"{job['title']} application - {profile['name']}"
    body = (f"Hello {job['company']} team,\n\n"
            f"I'm interested in the {job['title']} role. {profile.get('summary','')}\n\n"
            f"My skills in {', '.join(profile.get('skills', [])[:5])} line up well with what the role needs. "
            f"I've attached my resume and would welcome a short conversation.\n\n"
            f"Best regards,\n{profile['name']}\n{profile.get('linkedin','')}\n{profile.get('github','')}")
    return subject, body
