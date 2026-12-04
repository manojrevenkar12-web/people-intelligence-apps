"""Onboarding prefill: when an offer is accepted in Ashby, draft the HiBob record so nobody types it in again.

The draft goes to People Ops for one confirmation, not straight into HiBob: the contract terms in the offer are the
source of truth, and a person checks the mapping before payroll sees it.
"""
from __future__ import annotations

import pandas as pd


def draft(offer_id: str, t: dict[str, pd.DataFrame]) -> dict | None:
    o = t["offer"][t["offer"]["offer_id"] == offer_id]
    if o.empty:
        return None
    o = o.iloc[0]
    a = t["application"][t["application"]["application_id"] == o["application_id"]].iloc[0]
    j = t["job"][t["job"]["job_id"] == a["job_id"]].iloc[0]
    if o["employment_type"] != "FullTime":
        return {"skip": True, "reason": f"{o['employment_type']}: contractors are not HiBob employees"}
    first, _, last = (a["candidate_name"] or "").partition(" ")
    req = t["requisition"][t["requisition"]["req_id"] == j["req_id"]]
    team_people = t["person"][(t["person"]["department"] == j["department"]) & (t["person"]["status"] == "employed")]
    managers = team_people["manager_hibob_id"].dropna()
    manager = managers.mode().iloc[0] if len(managers) else None
    return {
        "skip": False,
        "hibob_payload": {"firstName": first, "surname": last, "home": {"privateEmail": a["candidate_email"]},
                          "work": {"startDate": o["start_date"], "department": j["department"], "reportsTo": {"id": manager},
                                   "custom": {"legalEntity": j["legal_entity"], "requisitionId": j["req_id"]}}},
        "checks": {"has_requisition": bool(len(req)), "manager_guess_from_team": manager is not None},
        "needs_confirmation": ["start date against the signed contract", "manager"] + ([] if len(req) else ["no approved requisition"]),
    }
