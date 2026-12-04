"""What each People system shows on a given day, in the shape of its API.

HiBob (HRIS), Ashby (ATS), Peakon (engagement surveys) and the FP&A headcount plan only know what someone entered,
including the mistakes the world planted. Payloads follow the vendors' public API shapes closely enough that a
connector written against them reads the real ones with a field map, not a rewrite.
"""
from __future__ import annotations

from datetime import date

from pia.world.company import World

STAGES = ["applied", "screen", "onsite", "offer"]
STAGE_TITLES = {"applied": "Application Review", "screen": "Recruiter Screen", "onsite": "Onsite", "offer": "Offer"}


def _iso(x: date | None) -> str | None:
    return x.isoformat() if x else None


def hibob_people(w: World, day: date) -> dict:
    """POST /v1/people/search (HiBob): every record created by ``day``, active or terminated."""
    out = []
    for p in w.people.values():
        if not p.hibob_id or not p.hibob_created or p.hibob_created > day:
            continue
        entered = p.hibob_end_entered is not None and p.hibob_end_entered <= day
        terminated = entered and p.end is not None and p.end < day        # terminated the day after the last working day
        mgr = p.hibob_manager_at(day)
        mgr_hb = w.people[mgr].hibob_id if mgr and mgr in w.people else None
        out.append({
            "id": p.hibob_id, "firstName": p.first, "surname": p.last, "displayName": p.name,
            "home": {"privateEmail": p.personal_email},
            "work": {"startDate": _iso(p.hibob_start), "department": w.team_name(p.team_at(day), day) if p.team_at(day) in w.teams else "Leadership",
                     "site": p.location, "reportsTo": {"id": mgr_hb} if mgr_hb else None, "custom": {"legalEntity": p.entity},
                     "title": f"Level {p.level}"},
            "internal": {"lifecycleStatus": "terminated" if terminated else "employed",
                         "terminationDate": _iso(p.end) if entered else None},
        })
    return {"employees": out}


def _stage(job, day: date) -> str | None:
    reached = [s for s in STAGES if s in job.stages and job.stages[s] <= day]
    return reached[-1] if reached else None


def ashby_jobs(w: World, day: date) -> dict:
    """POST /job.list (Ashby)."""
    out = []
    for j in w.jobs.values():
        if j.opened > day:
            continue
        status = "Closed" if j.closed and j.closed <= day else "Open"
        out.append({"id": j.jid, "title": f"{j.function} (Level {j.level})", "status": status, "openedAt": _iso(j.opened),
                    "closedAt": _iso(j.closed) if status == "Closed" else None,
                    "department": {"name": w.team_name(j.team, day), "legalEntity": w.teams[j.team].entity},
                    "customFields": [{"title": "Requisition ID", "value": j.rid}] if j.rid else []})
    return {"success": True, "results": out}


def ashby_applications(w: World, day: date) -> dict:
    """POST /application.list (Ashby): the leading application of each job and where it stands."""
    out = []
    for j in w.jobs.values():
        if j.opened > day:
            continue
        stage = _stage(j, day)
        hired = j.outcome == "hired" and j.closed and j.closed <= day
        cand = w.people[j.hire_pid] if hired and j.hire_pid else None
        out.append({"id": f"A{j.jid[1:]}", "job": {"id": j.jid},
                    "candidate": {"name": cand.name if cand else "Candidate", "primaryEmailAddress": {"value": cand.personal_email if cand else None}},
                    "currentInterviewStage": {"title": "Hired" if hired else STAGE_TITLES.get(stage or "applied")},
                    "status": "Hired" if hired else ("Archived" if j.outcome == "failed" and j.closed and j.closed <= day else "Active")})
    return {"success": True, "results": out}


def ashby_offers(w: World, day: date) -> dict:
    """POST /offer.list (Ashby): accepted offers with the start date the candidate signed."""
    out = []
    for j in w.jobs.values():
        if j.outcome != "hired" or not j.closed or j.closed > day:
            continue
        kind = "Contractor" if j.employment == "contractor" else "FullTime"
        out.append({"id": j.offer_id, "applicationId": f"A{j.jid[1:]}", "acceptanceStatus": "Accepted",
                    "latestVersion": {"startDate": _iso(j.offer_start), "customFields": [{"title": "Employment Type", "value": kind}]}})
    return {"success": True, "results": out}


def peakon_segments(w: World, day: date) -> dict:
    """GET /v1/segments (Peakon): team segments by the names the survey tool knows."""
    out = []
    for t in w.teams.values():
        stale = w.survey_map[t.tid]["stale"]
        name = t.name if stale else w.team_name(t.tid, day)
        out.append({"id": f"SEG{t.tid[1:]}", "name": name, "type": "department"})
    return {"data": out}


def peakon_scores(w: World, day: date) -> dict:
    """GET /v1/engagement/scores (Peakon): the latest round before ``day``."""
    rounds = sorted({s["day"] for s in w.surveys if s["day"] <= day.isoformat()})
    if not rounds:
        return {"data": [], "round": None}
    last = rounds[-1]
    return {"round": last, "data": [{"segmentId": f"SEG{s['team'][1:]}", "score": s["engagement"], "responses": s["responses"]}
                                    for s in w.surveys if s["day"] == last]}


def fpa_plan(w: World, day: date) -> dict:
    """The FP&A headcount plan (a shared sheet in most companies): approved requisitions known by ``day``."""
    out = []
    for r in w.reqs.values():
        if (r.created or r.quarter) > day:
            continue
        replaces = w.people[r.replaces].hibob_id if r.replaces else None
        out.append({"req_id": r.rid, "team": w.team_name(r.team, day), "legal_entity": w.teams[r.team].entity, "quarter": _iso(r.quarter),
                    "kind": r.kind, "level": r.level, "annual_budget_eur": r.budget, "target_start": _iso(r.target_start),
                    "replaces_hibob_id": replaces, "leave_date": _iso(r.leave_date), "status": "approved", "approved_on": _iso(r.created or r.quarter)})
    return {"requisitions": out}


def all_payloads(w: World, day: date) -> dict:
    return {"hibob": hibob_people(w, day), "ashby_jobs": ashby_jobs(w, day), "ashby_applications": ashby_applications(w, day),
            "ashby_offers": ashby_offers(w, day), "peakon_segments": peakon_segments(w, day), "peakon_scores": peakon_scores(w, day),
            "fpa": fpa_plan(w, day)}
