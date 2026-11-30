"""LangGraph orchestration (agentic AI). Each node is an agent with a clear input/output contract
over a shared state. A conditional edge routes jobs: portal auto-apply vs cold email.

    scrape -> filter -> score -> route -+-> apply -> find_email -> write_and_send -> report
                                        +--------> find_email -> ...
"""
from typing import TypedDict, List
from config import MIN_SCORE, AUTO_APPLY_SCORE
from memory import db
from agents import scraper, filter as flt, scorer, applier, email_finder, email_writer, mailer, reporter

class AgentState(TypedDict, total=False):
    profile: dict
    demo: bool
    run_id: int
    raw_jobs: List[dict]
    new_jobs: List[dict]
    matched: List[dict]
    to_apply: List[dict]
    to_email: List[dict]
    applied: List[dict]
    emailed: List[dict]
    report_path: str

def scrape_node(s):
    return {"raw_jobs": scraper.run_scrapers(s["profile"], demo=s.get("demo", False))}

def filter_node(s):
    return {"new_jobs": flt.filter_and_dedupe(s["raw_jobs"], s["profile"])}

def score_node(s):
    scored = scorer.score_jobs(s["new_jobs"], s["profile"])
    matched = [j for j in scored if j["score"] >= MIN_SCORE]
    for j in scored:
        if j["score"] < MIN_SCORE:
            db.update_job(j["hash"], status="low_score")
    print(f"[score] {len(matched)} of {len(scored)} jobs at or above {MIN_SCORE}")
    return {"matched": matched}

def route_node(s):
    to_apply, to_email = [], []
    for j in s["matched"]:
        if j["score"] >= AUTO_APPLY_SCORE and applier.supports_auto_apply(j["url"]):
            to_apply.append(j)
        else:
            to_email.append(j)
    print(f"[route] {len(to_apply)} to portal auto-apply, {len(to_email)} to cold email")
    return {"to_apply": to_apply, "to_email": to_email}

def route_decision(s):
    return "apply" if s["to_apply"] else "find_email"

def apply_node(s):
    applied, fallback = [], list(s["to_email"])
    for j in s["to_apply"]:
        status = "apply_dry_run" if s.get("demo") else applier.apply_to_job(j, s["profile"])  # demo URLs are fake
        print(f"[apply] {j['company']}: {status}")
        db.update_job(j["hash"], status=status, action="portal_apply")
        if status == "apply_failed":
            fallback.append(j)  # fall back to cold email
        else:
            applied.append(j)
    return {"applied": applied, "to_email": fallback}

def find_email_node(s):
    for j in s["to_email"]:
        if db.already_emailed_company(j["company"]):
            j["hr_email"] = None
            continue
        found = email_finder.find_hr_email(j)
        j["hr_email"] = found[0] if found else None
        j["hr_source"] = found[1] if found else None
        print(f"[email_finder] {j['company']}: {j['hr_email']} ({j['hr_source']})")
    return {"to_email": s["to_email"]}

def write_and_send_node(s):
    emailed = []
    for j in s["to_email"]:
        if not j.get("hr_email"):
            db.update_job(j["hash"], status="no_contact")
            continue
        subject, body = email_writer.write_email(j, s["profile"])
        status = mailer.send_cold_email(j, j["hr_email"], subject, body, s["profile"])
        db.update_job(j["hash"], status=f"email_{status}", action="cold_email")
        print(f"[mailer] {j['company']}: {status}")
        if status in ("sent", "dry_run"):
            emailed.append(j)
    return {"emailed": emailed}

def report_node(s):
    path = reporter.build_and_send_report(s)
    return {"report_path": path}

def build_graph():
    from langgraph.graph import StateGraph, END
    g = StateGraph(AgentState)
    for name, fn in [("scrape", scrape_node), ("filter", filter_node), ("score", score_node),
                     ("route", route_node), ("apply", apply_node), ("find_email", find_email_node),
                     ("write_and_send", write_and_send_node), ("report", report_node)]:
        g.add_node(name, fn)
    g.set_entry_point("scrape")
    g.add_edge("scrape", "filter")
    g.add_edge("filter", "score")
    g.add_edge("score", "route")
    g.add_conditional_edges("route", route_decision, {"apply": "apply", "find_email": "find_email"})
    g.add_edge("apply", "find_email")
    g.add_edge("find_email", "write_and_send")
    g.add_edge("write_and_send", "report")
    g.add_edge("report", END)
    return g.compile()

def run_sequential(state):
    """Fallback runner with identical logic if langgraph isn't installed."""
    for fn in (scrape_node, filter_node, score_node, route_node):
        state.update(fn(state))
    if route_decision(state) == "apply":
        state.update(apply_node(state))
    for fn in (find_email_node, write_and_send_node, report_node):
        state.update(fn(state))
    return state

def run_pipeline(profile, demo=False):
    run_id = db.start_run()
    state = {"profile": profile, "demo": demo, "run_id": run_id}
    try:
        state = build_graph().invoke(state)
    except ImportError:
        print("[graph] langgraph not installed - using sequential runner")
        state = run_sequential(state)
    db.finish_run(run_id, scraped=len(state.get("raw_jobs", [])), new_jobs=len(state.get("new_jobs", [])),
                  matched=len(state.get("matched", [])), applied=len(state.get("applied", [])),
                  emailed=len(state.get("emailed", [])))
    return state
