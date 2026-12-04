"""People data integrity checks across HiBob, Ashby, Peakon and the FP&A plan, run after every nightly sync.

Each check names who owns the fix and what the fix is, because an issue nobody owns is not fixed. Some checks also
fire on things that are not errors (a later start agreed in HiBob but not in Ashby; a requisition whose job opens
late); the lab counts those as false alarms and charges their review time.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, timedelta

import pandas as pd


@dataclass(frozen=True)
class Issue:
    rule: str
    key: str
    legal_entity: str | None
    detail: str
    owner: str
    fix: str
    severity: str

    def as_dict(self) -> dict:
        return asdict(self)


RULES = {
    "hire_without_hris": ("People Ops", "Create the HiBob record from the accepted offer (prefilled by the onboarding workflow)", "high"),
    "start_date_mismatch": ("People Ops", "Confirm the start date with the hiring manager; correct HiBob or the Ashby offer", "high"),
    "leaver_still_employed": ("People Ops", "Enter the termination in HiBob; IT offboarding follows", "high"),
    "manager_inactive": ("People Partner", "Assign the interim manager in HiBob", "medium"),
    "duplicate_active_record": ("People Ops", "Terminate the old entity's record after the transfer date", "high"),
    "orphan_requisition": ("Talent Acquisition", "Open the Ashby job or release the budget with FP&A", "medium"),
    "unbudgeted_job": ("Talent Acquisition", "Link the job to an approved requisition or pause it", "medium"),
    "survey_segment_unknown": ("People Analytics", "Map the survey segment to the current HiBob department", "low"),
}


def _d(s) -> date | None:
    return date.fromisoformat(s) if isinstance(s, str) and s else None


def check(t: dict[str, pd.DataFrame], today: date) -> list[Issue]:
    out: list[Issue] = []
    person, job, app, offer, req = t["person"], t["job"], t["application"], t["offer"], t["requisition"]

    def add(rule: str, key: str, ent, detail: str) -> None:
        owner, fix, sev = RULES[rule]
        out.append(Issue(rule, str(key), ent if isinstance(ent, str) else None, detail, owner, fix, sev))

    emp = person[person["status"] == "employed"]
    by_email = person.groupby("personal_email")
    emails = set(person["personal_email"].dropna())
    hires = offer.merge(app, on="application_id", how="left").merge(job[["job_id", "legal_entity"]], on="job_id", how="left")
    hires = hires[(hires["status_x"] == "Accepted") & (hires["employment_type"] == "FullTime")]
    for _, h in hires.iterrows():
        start = _d(h["start_date"])
        if not start or not h["candidate_email"]:
            continue
        if h["candidate_email"] not in emails:
            if start < today:
                add("hire_without_hris", h["offer_id"], h["legal_entity"], f"{h['candidate_name']} accepted an offer to start {start}, no HiBob record")
            continue
        for _, p in by_email.get_group(h["candidate_email"]).iterrows():
            ps = _d(p["start_date"])
            if ps and ps != start and abs((ps - start).days) <= 45:
                add("start_date_mismatch", p["hibob_id"], p["legal_entity"], f"HiBob start {ps}, accepted offer {start}")
    status = dict(zip(person["hibob_id"], person["status"], strict=True))
    term = dict(zip(person["hibob_id"], person["termination_date"], strict=True))
    for _, r in req[(req["kind"] == "backfill") & req["replaces_hibob_id"].notna()].iterrows():
        leave = _d(r["leave_date"])
        if leave and leave < today - timedelta(days=1) and status.get(r["replaces_hibob_id"]) == "employed":
            add("leaver_still_employed", r["replaces_hibob_id"], r["legal_entity"], f"FP&A backfill {r['req_id']} says the last day was {leave}")
    for _, p in emp[emp["manager_hibob_id"].notna()].iterrows():
        m = p["manager_hibob_id"]
        mt = _d(term.get(m))
        if m not in status or status[m] == "terminated" or (mt and mt < today):
            add("manager_inactive", p["hibob_id"], p["legal_entity"], f"reports to {m}, who has left")
    open_ended = emp[emp["termination_date"].isna()]            # a record with a pending exit is a transfer in progress
    dup = open_ended.groupby("personal_email").size()
    for email in dup[dup > 1].index:
        ents = sorted(set(emp.loc[emp["personal_email"] == email, "legal_entity"].dropna()))
        add("duplicate_active_record", email, ents[0] if ents else None, f"{dup[email]} active records in {', '.join(ents)}")
    linked = set(job["req_id"].dropna())
    for _, r in req.iterrows():
        approved = _d(r["approved_on"]) or _d(r["quarter"])
        if r["req_id"] not in linked and approved and today >= approved + timedelta(days=21):
            add("orphan_requisition", r["req_id"], r["legal_entity"], f"approved for {r['team']} on {approved}, no Ashby job after 3 weeks")
    known = set(req["req_id"])
    for _, j in job[job["status"] == "Open"].iterrows():
        if not j["req_id"] or j["req_id"] not in known:
            add("unbudgeted_job", j["job_id"], j["legal_entity"], f"{j['title']} in {j['department']} has no approved requisition")
    depts = set(emp["department"].dropna())
    for _, s in t["survey_segment"].iterrows():
        if s["name"] not in depts:
            add("survey_segment_unknown", s["name"], None, f"survey segment '{s['name']}' matches no current HiBob department")
    return out
