"""People products roadmap and build-vs-buy, computed from measured value.

Each candidate's yearly value comes from the held-out report (hours saved at the People Ops rate, issue-days avoided
at the assumed cost per day). The roadmap ranks by RICE (reach x impact x confidence / effort); build-vs-buy compares
three-year cost of building and running against buying and integrating, and says when value does not cover either.
"""
from __future__ import annotations

from pia.paths import world_config


def component_values(summary: dict, hour_eur: float) -> dict:
    """Yearly euro value of each measured component, status quo minus apps (with the AI assistant)."""
    sq, ai = summary["status_quo"], summary["apps_ai"]
    w = world_config()["work_minutes"]
    hires = summary.get("_hires", 0)
    leavers = summary.get("_leavers", 0)
    entry = hires * (w["hris_entry_per_hire"]["manual"] - w["hris_entry_per_hire"]["apps"]) + leavers * (
        w["hris_exit_per_leaver"]["manual"] - w["hris_exit_per_leaver"]["apps"])
    recon = 12 * (w["monthly_reconciliation"]["manual"] - w["monthly_reconciliation"]["apps"]) + 4 * (
        w["quarterly_audit"]["manual"] - w["quarterly_audit"]["apps"])
    report = 12 * (w["workforce_report_monthly"]["manual"] - w["workforce_report_monthly"]["apps"])
    calib = sq["reviews"] * w["calibration_per_person"]["manual"] - (ai["reviews"] * w["calibration_per_person"]["apps"]
                                                                     + ai["committee_cases"] * w["calibration_flagged_case"]["apps"])
    return {"integrity_eur": sq["issue_eur"] - ai["issue_eur"], "integrity_hours": recon / 60 * hour_eur, "entry_hours": entry / 60 * hour_eur,
            "report_hours": report / 60 * hour_eur, "calibration_hours": calib / 60 * hour_eur}


def plan(intake: dict, summary: dict, hour_eur: float) -> list[dict]:
    vals = component_values(summary, hour_eur)
    wk = intake["effort_week_eur"]
    years = intake["horizon_years"]
    rows = []
    for p in intake["products"]:
        value = sum(vals.get(k, 0.0) for k in p["value_from"])
        impact = 3 if value >= 50_000 else 2 if value >= 20_000 else 1 if value >= 8_000 else 0.5 if value > 0 else 0.25
        b = p["build"]
        build_cost = b["weeks"] * wk + years * b["run_eur_per_year"]
        buy = p["buy"]
        buy_cost = None if buy["eur_per_year"] is None else (buy["weeks"] or 0) * wk + years * buy["eur_per_year"]
        if buy_cost is None:
            choice = "build"
        elif buy_cost <= build_cost:
            choice = "buy"
        else:
            choice = "build"
        rice = p["reach_per_quarter"] * impact * p["confidence"] / max(b["weeks"], 1)
        rows.append({"id": p["id"], "name": p["name"], "value_eur_per_year": round(value), "reach": p["reach_per_quarter"], "impact": impact,
                     "confidence": p["confidence"], "effort_weeks": b["weeks"], "rice": round(rice, 1), "build_3y_eur": round(build_cost),
                     "buy_3y_eur": None if buy_cost is None else round(buy_cost), "buy_category": buy["category"], "choice": choice,
                     "value_3y_eur": round(value * years),
                     "pays_back": (value * years) >= min(build_cost, buy_cost if buy_cost is not None else build_cost)})
    return sorted(rows, key=lambda r: -r["rice"])
