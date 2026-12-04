"""HTTP API: the mock vendors (HiBob, Ashby, Peakon, FP&A) and the People apps on top of the synced model.

    uvicorn pia.api:app            # PIA_SEED, PIA_TODAY and PIA_DB choose the world, the day and the database
"""
from __future__ import annotations

import os
from datetime import date
from functools import lru_cache

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from pia.apps import builder, calibration, integrity, onboarding, orgdesign, workforce
from pia.connectors import client, normalise
from pia.db.store import Store
from pia.paths import apps_config
from pia.systems import views
from pia.world.company import build, quarter_end

app = FastAPI(title="People Intelligence Apps", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@lru_cache
def world():
    return build(int(os.environ.get("PIA_SEED", "1")))


@lru_cache
def store() -> Store:
    return Store(os.environ.get("PIA_DB", "sqlite:///data/people.sqlite"))


def today(as_of: str | None) -> date:
    return date.fromisoformat(as_of or os.environ.get("PIA_TODAY", "2026-09-30"))


# ---------------------------------------------------------------- mock vendors (the shape of their public APIs)
@app.post("/mock/hibob/v1/people/search")
def hibob_search(body: dict | None = None, as_of: str | None = None) -> dict:
    return views.hibob_people(world(), today(as_of))


@app.post("/mock/ashby/job.list")
def ashby_jobs(body: dict | None = None, as_of: str | None = None) -> dict:
    return views.ashby_jobs(world(), today(as_of))


@app.post("/mock/ashby/application.list")
def ashby_apps(body: dict | None = None, as_of: str | None = None) -> dict:
    return views.ashby_applications(world(), today(as_of))


@app.post("/mock/ashby/offer.list")
def ashby_offers(body: dict | None = None, as_of: str | None = None) -> dict:
    return views.ashby_offers(world(), today(as_of))


@app.get("/mock/peakon/v1/segments")
def peakon_segments(as_of: str | None = None) -> dict:
    return views.peakon_segments(world(), today(as_of))


@app.get("/mock/peakon/v1/engagement/scores")
def peakon_scores(as_of: str | None = None) -> dict:
    return views.peakon_scores(world(), today(as_of))


@app.get("/mock/fpa/requisitions")
def fpa(as_of: str | None = None) -> dict:
    return views.fpa_plan(world(), today(as_of))


# ---------------------------------------------------------------- the apps
@app.post("/sync/run")
def sync_run(as_of: str | None = None) -> dict:
    """Pull every system, rebuild the model, run the integrity checks, upsert issues (n8n calls this nightly)."""
    from fastapi.testclient import TestClient
    day = today(as_of)
    local = os.environ.get("PIA_VENDORS", "mock") == "mock"
    payloads = client.fetch_all(TestClient(app) if local else None, client.Endpoints("/mock/hibob", "/mock/ashby", "/mock/peakon", "/mock/fpa")
                                if local else None, as_of=day.isoformat())
    t = normalise.model(payloads)
    store().write_model(t)
    issues = integrity.check(t, day)
    counts = store().upsert_issues(issues, day)
    return {"as_of": day.isoformat(), "rows": {k: len(v) for k, v in t.items()}, "issues": counts,
            "by_rule": {r: sum(1 for i in issues if i.rule == r) for r in integrity.RULES}}


@app.get("/integrity/issues")
def issues(status: str = "open") -> list[dict]:
    return store().read("select * from issue where status = :s order by severity, first_seen", {"s": status}).to_dict("records")


@app.get("/connectors/{name}")
def connector(name: str) -> list[dict]:
    tables = {"hibob": "person", "ashby": "job", "peakon": "survey_score", "fpa": "requisition"}
    if name not in tables:
        raise HTTPException(404, f"unknown connector {name}")
    return store().read(f"select * from {tables[name]}").to_dict("records")


@app.get("/workforce/forecast")
def forecast(method: str = Query("funnel", pattern="^(plan|funnel)$"), as_of: str | None = None) -> dict:
    day = today(as_of)
    t = store().model()
    f = workforce.forecast(t, day, quarter_end(day), method, workforce.learn([], {}))
    return {"as_of": day.isoformat(), "quarter_end": quarter_end(day).isoformat(), "method": method,
            "departments": {k: round(v, 1) for k, v in sorted(f.items())}}


@app.get("/org/stats")
def org(scenario: str = Query("as_is", pattern="^(as_is|integrate)$")) -> dict:
    person = store().read("select * from person")
    if scenario == "integrate":
        mgr, reps = orgdesign.integrate(person)
        return orgdesign.stats(person, mgr, reps)
    return orgdesign.stats(person) | {"by_entity": orgdesign.by_entity(person)}


@app.post("/calibration/run")
def calibrate(cycle: str = "2026-06-30", method: str = Query("evidence", pattern="^(raw|zscore|evidence)$")) -> dict:
    rv = [r for r in world().reviews if r["cycle"] == cycle]
    if not rv:
        raise HTTPException(404, f"no reviews for {cycle}")
    c = apps_config()["calibration"]
    res = calibration.calibrate(rv, method, c["flag_gap"], c["shrink"], c["reader"])
    cases = [{k: r[k] for k in ("pid", "manager", "rating", "final", "reason")} for r in res if r.get("flagged")]
    return {"cycle": cycle, "method": method, "reviews": len(res), "committee_cases": cases[:200], "changed": sum(r["final"] != r["rating"] for r in res)}


@app.post("/builder/check")
def builder_check(manifest: dict) -> dict:
    v = builder.check(manifest)
    return v.as_dict() | {"n8n": None if v.lane == "blocked" else builder.n8n_skeleton(manifest)}


@app.post("/webhooks/ashby/offer-accepted")
def offer_accepted(event: dict) -> dict:
    """Ashby webhook (offer accepted): returns the HiBob draft for People Ops to confirm."""
    offer_id = (event.get("data") or {}).get("offer", {}).get("id") or event.get("offer_id")
    d = onboarding.draft(offer_id, store().model())
    if d is None:
        raise HTTPException(404, f"offer {offer_id} not in the synced model; run /sync/run first")
    return d
