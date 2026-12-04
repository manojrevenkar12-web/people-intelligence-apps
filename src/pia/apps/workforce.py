"""Workforce plan: where each team's headcount will land at quarter end, reconciled with the FP&A plan.

Two forecasts from the same synced data:

- ``plan`` is the spreadsheet most People and FP&A teams keep: today's HiBob headcount, plus every approved
  requisition whose target start falls in the quarter, minus known leavers. It assumes every job is filled on time.
- ``funnel`` weighs each open job by the chance it turns into a start before quarter end, learned from the app's own
  past snapshots (stage reached, days left), adds accepted offers starting in the quarter, subtracts known leavers, and
  corrects for the leavers who have not resigned yet with the rate seen in past quarters.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date

import pandas as pd

STAGE_ORDER = ["Application Review", "Recruiter Screen", "Onsite", "Offer", "Hired"]


def _d(s) -> date | None:
    return date.fromisoformat(s) if isinstance(s, str) and s else None


def _bucket(days_left: int) -> str:
    return "<30" if days_left < 30 else ("30-60" if days_left < 60 else "60+")


def snapshot(t: dict[str, pd.DataFrame], today: date, quarter_end: date) -> list[dict]:
    """Open jobs and where they stand; stored nightly so later quarters can learn conversion."""
    open_jobs = t["job"][t["job"]["status"] == "Open"].merge(t["application"][["job_id", "stage"]], on="job_id", how="left")
    days_left = (quarter_end - today).days
    return [{"job_id": j["job_id"], "department": j["department"], "stage": j["stage"] or "Application Review", "bucket": _bucket(days_left),
             "snapshot_day": today.isoformat(), "quarter_end": quarter_end.isoformat()} for _, j in open_jobs.iterrows()]


def learn(history: list[dict], outcomes: dict[str, date | None]) -> dict:
    """P(start by quarter end | stage, days left), with a prior so thin cells do not swing; ``outcomes`` maps a job id
    to the start date of its hire (None if no hire)."""
    n = defaultdict(float)
    k = defaultdict(float)
    for h in history:
        key = (h["stage"], h["bucket"])
        start = outcomes.get(h["job_id"])
        n[key] += 1
        k[key] += 1 if (start and start <= date.fromisoformat(h["quarter_end"])) else 0
    prior = {"Application Review": 0.15, "Recruiter Screen": 0.25, "Onsite": 0.4, "Offer": 0.8}
    rates = {}
    for stage in prior:
        for b in ("<30", "30-60", "60+"):
            a = 4.0
            rates[(stage, b)] = (k[(stage, b)] + a * prior[stage]) / (n[(stage, b)] + a)
    return rates


def forecast(t: dict[str, pd.DataFrame], today: date, quarter_end: date, method: str, rates: dict | None = None,
             unseen_leaver_rate: float = 0.0) -> dict[str, float]:
    """Expected employees per HiBob department at ``quarter_end``."""
    person, req, job, offer, app = t["person"], t["requisition"], t["job"], t["offer"], t["application"]
    emp = person[(person["status"] == "employed") & person["start_date"].map(lambda s: bool(_d(s) and _d(s) <= today))]
    hc = emp.groupby("department").size().astype(float).to_dict()
    out = defaultdict(float, hc)
    leave = req[(req["kind"] == "backfill")].copy()
    leave["ld"] = leave["leave_date"].map(_d)
    terms = person[person["termination_date"].notna()].copy()
    terms["td"] = terms["termination_date"].map(_d)
    leavers = set()
    for _, r in leave.iterrows():
        if r["ld"] and today < r["ld"] <= quarter_end and r["replaces_hibob_id"] not in leavers:
            leavers.add(r["replaces_hibob_id"])
            dept = person.loc[person["hibob_id"] == r["replaces_hibob_id"], "department"]
            out[dept.iloc[0] if len(dept) else r["team"]] -= 1
    for _, p in terms.iterrows():
        if p["td"] and today < p["td"] <= quarter_end and p["hibob_id"] not in leavers:
            leavers.add(p["hibob_id"])
            out[p["department"]] -= 1
    if method == "plan":
        for _, r in req.iterrows():
            ts = _d(r["target_start"])
            if ts and today < ts <= quarter_end:
                out[r["team"]] += 1
        return dict(out)
    accepted = offer[(offer["status"] == "Accepted") & (offer["employment_type"] == "FullTime")].merge(app, on="application_id").merge(
        job[["job_id", "department"]], on="job_id")
    for _, o in accepted.iterrows():
        s = _d(o["start_date"])
        if s and today < s <= quarter_end:
            out[o["department"]] += 1
    days_left = (quarter_end - today).days
    for s in snapshot(t, today, quarter_end):
        if s["stage"] in ("Hired",):
            continue
        out[s["department"]] += (rates or {}).get((s["stage"], s["bucket"]), 0.0)
    for dept in list(out):
        out[dept] -= hc.get(dept, 0.0) * unseen_leaver_rate * days_left / 91
    return dict(out)
