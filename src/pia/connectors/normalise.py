"""Turn the vendor payloads into one people model (the tables in ``db/schema.sql``).

The same functions run in the sync service (fed by HTTP connectors) and in the lab (fed by the world directly); a
test checks both paths give identical tables.
"""
from __future__ import annotations

import pandas as pd

PERSON = ["hibob_id", "first_name", "last_name", "personal_email", "legal_entity", "department", "site", "manager_hibob_id", "start_date",
          "status", "termination_date"]
JOB = ["job_id", "title", "department", "legal_entity", "status", "opened_at", "closed_at", "req_id"]
APPLICATION = ["application_id", "job_id", "candidate_name", "candidate_email", "stage", "status"]
OFFER = ["offer_id", "application_id", "status", "start_date", "employment_type"]
REQ = ["req_id", "team", "legal_entity", "quarter", "kind", "level", "annual_budget_eur", "target_start", "replaces_hibob_id", "leave_date",
       "status", "approved_on"]
SEGMENT = ["segment_id", "name"]
SCORE = ["round", "segment_id", "score", "responses"]


def _custom(fields: list[dict], title: str):
    return next((f.get("value") for f in fields or [] if f.get("title") == title), None)


def people(hibob: dict) -> pd.DataFrame:
    rows = []
    for e in hibob.get("employees", []):
        w = e.get("work") or {}
        rows.append({"hibob_id": e["id"], "first_name": e.get("firstName"), "last_name": e.get("surname"),
                     "personal_email": ((e.get("home") or {}).get("privateEmail") or "").lower() or None,
                     "legal_entity": (w.get("custom") or {}).get("legalEntity"), "department": w.get("department"), "site": w.get("site"),
                     "manager_hibob_id": (w.get("reportsTo") or {}).get("id"), "start_date": w.get("startDate"),
                     "status": (e.get("internal") or {}).get("lifecycleStatus"), "termination_date": (e.get("internal") or {}).get("terminationDate")})
    return pd.DataFrame(rows, columns=PERSON)


def jobs(payload: dict) -> pd.DataFrame:
    rows = [{"job_id": j["id"], "title": j.get("title"), "department": (j.get("department") or {}).get("name"),
             "legal_entity": (j.get("department") or {}).get("legalEntity"), "status": j.get("status"), "opened_at": j.get("openedAt"),
             "closed_at": j.get("closedAt"), "req_id": _custom(j.get("customFields"), "Requisition ID")} for j in payload.get("results", [])]
    return pd.DataFrame(rows, columns=JOB)


def applications(payload: dict) -> pd.DataFrame:
    rows = [{"application_id": a["id"], "job_id": (a.get("job") or {}).get("id"), "candidate_name": (a.get("candidate") or {}).get("name"),
             "candidate_email": (((a.get("candidate") or {}).get("primaryEmailAddress") or {}).get("value") or "").lower() or None,
             "stage": (a.get("currentInterviewStage") or {}).get("title"), "status": a.get("status")} for a in payload.get("results", [])]
    return pd.DataFrame(rows, columns=APPLICATION)


def offers(payload: dict) -> pd.DataFrame:
    rows = [{"offer_id": o["id"], "application_id": o.get("applicationId"), "status": o.get("acceptanceStatus"),
             "start_date": (o.get("latestVersion") or {}).get("startDate"),
             "employment_type": _custom((o.get("latestVersion") or {}).get("customFields"), "Employment Type")} for o in payload.get("results", [])]
    return pd.DataFrame(rows, columns=OFFER)


def requisitions(fpa: dict) -> pd.DataFrame:
    return pd.DataFrame(fpa.get("requisitions", []), columns=REQ)


def segments(payload: dict) -> pd.DataFrame:
    return pd.DataFrame([{"segment_id": s["id"], "name": s["name"]} for s in payload.get("data", [])], columns=SEGMENT)


def scores(payload: dict) -> pd.DataFrame:
    return pd.DataFrame([{"round": payload.get("round"), **{k: s[k] for k in ("segmentId", "score", "responses")}} for s in payload.get("data", [])]
                        ).rename(columns={"segmentId": "segment_id"}).reindex(columns=SCORE)


def model(p: dict) -> dict[str, pd.DataFrame]:
    """All tables from one set of payloads (keys as in ``systems.views.all_payloads``)."""
    return {"person": people(p["hibob"]), "job": jobs(p["ashby_jobs"]), "application": applications(p["ashby_applications"]),
            "offer": offers(p["ashby_offers"]), "requisition": requisitions(p["fpa"]), "survey_segment": segments(p["peakon_segments"]),
            "survey_score": scores(p["peakon_scores"])}
