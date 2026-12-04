from datetime import date

import numpy as np
import pandas as pd
import pytest

from pia.apps import builder, calibration, onboarding, orgdesign, workforce
from pia.connectors.normalise import model
from pia.paths import CONFIG
from pia.systems.views import all_payloads
from pia.world.company import quarter_end


def test_reader_handles_negation_but_not_every_managers_words():
    assert calibration.read_items("Never missed the Q2 filing release; led the ELSTER integration fix; attended the churn analysis.") == [1, 2, 0]
    assert calibration.read_items("Was expected to have shipped the refund-status page but did not.") == [-1]
    assert calibration.read_items("Spearheaded the self-employed launch.") == [0]        # a verb it does not know: counted as nothing


def test_evidence_calibration_beats_raw_and_zscore_and_explains_itself(world):
    rv = [r for r in world.reviews if r["cycle"] == "2026-12-15"]
    raw = calibration.quality(calibration.calibrate(rv, "raw"), 0.2)
    z = calibration.quality(calibration.calibrate(rv, "zscore"), 0.2)
    res = calibration.calibrate(rv, "evidence", 1.5)
    ev = calibration.quality(res, 0.2)
    assert ev["spearman"] > raw["spearman"] and ev["spearman"] > z["spearman"]
    assert all(r["reason"] for r in res if r["flagged"])
    assert 0.05 < ev["flagged"] / ev["reviews"] < 0.25


def test_zscore_punishes_a_strong_team():
    rows = []
    for m, base in (("strong", 4.2), ("weak", 2.2)):
        for i in range(6):
            rows.append({"pid": f"{m}{i}", "manager": m, "rating": int(round(base)), "note": "Led the churn analysis.", "true_perf": base - 3, "labels": [2]})
    z = calibration.calibrate(rows, "zscore")
    assert {r["final"] for r in z if r["manager"] == "strong"} == {r["final"] for r in z if r["manager"] == "weak"}


def test_funnel_forecast_learns_and_beats_the_plan(world, detected):
    t0, q = date(2026, 4, 1), date(2026, 4, 1)
    _, snaps, tables = detected
    outcomes = {j.jid: (j.actual_start if j.outcome == "hired" and j.employment == "employee" else None) for j in world.jobs.values()}
    rates = workforce.learn([s for s in snaps if date.fromisoformat(s["quarter_end"]) < q], outcomes)
    assert rates[("Offer", "<30")] > rates[("Application Review", "60+")]
    t = tables[t0]
    qe = quarter_end(q)
    names = {world.team_name(tid, q): tid for tid in world.teams}
    err = {}
    for m in ("plan", "funnel"):
        f = workforce.forecast(t, q, qe, m, rates)
        err[m] = np.mean([abs(f.get(n, 0) - world.headcount(qe, tid)) for n, tid in names.items()])
    assert err["funnel"] < err["plan"]


def test_org_integration_removes_tiny_spans(world):
    t = model(all_payloads(world, date(2026, 12, 31)))
    before = orgdesign.stats(t["person"])
    mgr, reps = orgdesign.integrate(t["person"])
    after = orgdesign.stats(t["person"], mgr, reps)
    assert after["managers_with_1_or_2"] < before["managers_with_1_or_2"] and after["people"] == before["people"]


def test_onboarding_draft_from_an_accepted_offer(world):
    t = model(all_payloads(world, date(2026, 9, 30)))
    hired = t["offer"][t["offer"]["employment_type"] == "FullTime"].iloc[0]
    d = onboarding.draft(hired["offer_id"], t)
    assert not d["skip"] and d["hibob_payload"]["work"]["startDate"] == hired["start_date"]
    contractor = t["offer"][t["offer"]["employment_type"] == "Contractor"]
    if len(contractor):
        assert onboarding.draft(contractor.iloc[0]["offer_id"], t)["skip"]


@pytest.mark.parametrize("name,lane", [("Sick-leave pattern alert", "blocked"), ("CV screening assistant", "blocked"),
                                       ("Review evidence assistant", "dpo_and_works_council"), ("Interview kit generator", "self_serve"),
                                       ("Onboarding prefill", "people_tech_review")])
def test_builder_lanes(name, lane):
    m = next(x for x in builder.load(CONFIG / "builder" / "requests.yml") if x["name"] == name)
    v = builder.check(m)
    assert v.lane == lane and v.reasons


def test_builder_skeleton_has_the_review_step_and_no_dangling_links():
    m = next(x for x in builder.load(CONFIG / "builder" / "requests.yml") if x["name"] == "Review evidence assistant")
    wf = builder.n8n_skeleton(m)
    names = {n["name"] for n in wf["nodes"]}
    assert any(n.startswith("Human review") for n in names)
    for src, c in wf["connections"].items():
        assert src in names and all(x["node"] in names for x in c["main"][0])


def test_normalise_handles_empty_payloads():
    t = model({"hibob": {}, "ashby_jobs": {}, "ashby_applications": {}, "ashby_offers": {}, "peakon_segments": {}, "peakon_scores": {},
               "fpa": {}})
    assert all(isinstance(v, pd.DataFrame) and v.empty for v in t.values())
