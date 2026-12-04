import json
import re

import pytest
from fastapi.testclient import TestClient

from pia.paths import ROOT


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("PIA_DB", f"sqlite:///{tmp_path}/p.sqlite")
    monkeypatch.setenv("PIA_TODAY", "2026-09-30")
    from pia import api
    api.store.cache_clear()
    return TestClient(api.app)


def test_sync_over_http_matches_the_direct_path(client, world):
    from datetime import date

    from pia.apps import integrity
    from pia.connectors.normalise import model
    from pia.systems.views import all_payloads
    r = client.post("/sync/run", params={"as_of": "2026-09-30"}).json()
    direct = integrity.check(model(all_payloads(world, date(2026, 9, 30))), date(2026, 9, 30))
    assert r["issues"]["open"] == len(direct)
    assert len(client.get("/integrity/issues").json()) == len(direct)


def test_issues_resolve_when_they_disappear(client):
    client.post("/sync/run", params={"as_of": "2026-09-30"})
    r = client.post("/sync/run", params={"as_of": "2026-12-31"}).json()
    assert r["issues"]["resolved"] > 0
    assert client.get("/integrity/issues", params={"status": "resolved"}).json()


def test_apps_endpoints(client):
    client.post("/sync/run", params={"as_of": "2026-09-30"})
    assert client.get("/workforce/forecast", params={"method": "plan"}).json()["departments"]
    assert client.get("/org/stats", params={"scenario": "integrate"}).json()["managers"] > 0
    assert client.post("/calibration/run", params={"cycle": "2026-06-30"}).json()["reviews"] > 100
    assert client.get("/connectors/nope").status_code == 404


def test_offer_webhook_drafts_hibob_record(client):
    client.post("/sync/run", params={"as_of": "2026-09-30"})
    offers = client.post("/mock/ashby/offer.list", params={"as_of": "2026-09-30"}).json()["results"]
    full = next(o for o in offers if o["latestVersion"]["customFields"][0]["value"] == "FullTime")
    d = client.post("/webhooks/ashby/offer-accepted", json={"data": {"offer": {"id": full["id"]}}}).json()
    assert d["hibob_payload"]["work"]["startDate"] == full["latestVersion"]["startDate"]


def test_builder_endpoint_blocks_health_data(client):
    m = {"name": "x", "data": ["health"], "model": {"provider": "internal_gateway", "region": "eu"}, "decision": {}, "tests": 9}
    r = client.post("/builder/check", json=m).json()
    assert r["lane"] == "blocked" and r["n8n"] is None


@pytest.mark.parametrize("f", sorted((ROOT / "n8n").glob("*.json")))
def test_n8n_workflows_are_wired_and_call_real_routes(f, client):
    wf = json.loads(f.read_text())
    names = {n["name"] for n in wf["nodes"]}
    for src, c in wf["connections"].items():
        assert src in names and all(x["node"] in names for branch in c["main"] for x in branch)
    routes = {r.path for r in client.app.routes}
    for n in wf["nodes"]:
        url = n["parameters"].get("url", "")
        m = re.match(r"=\{\{\$env\.PIA_API\}\}(/[^?]*)", url)
        if m:
            assert m.group(1) in routes, f"{f.name}: {m.group(1)} is not an API route"
