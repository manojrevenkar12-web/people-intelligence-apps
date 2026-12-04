"""Builder kit: lets People colleagues who are not engineers ship agentic workflows, with the checks People data needs.

A builder describes the workflow in a manifest (systems, data, model, whether it decides anything about a person).
The kit sorts it into one of four lanes and says why, then writes the n8n skeleton for every workflow it does not
block. The lanes follow the rules that apply to people data in Germany and the EU:

- GDPR Art. 9: health and other special-category data never goes to a model; Art. 22: no decision with legal or
  similarly significant effect about a person without a human in the loop.
- EU AI Act Annex III (4): AI used to select candidates or evaluate employees is high-risk.
- BetrVG §87(1) no. 6: tools able to monitor employees' behaviour or performance need the works council's agreement.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

LANES = ["self_serve", "people_tech_review", "dpo_and_works_council", "blocked"]
SENSITIVE = {"compensation", "performance", "candidate", "engagement_free_text"}
SPECIAL = {"health", "special_category"}
SYSTEMS_OF_RECORD = {"hibob", "ashby"}


@dataclass
class Verdict:
    name: str
    lane: str
    reasons: list[str] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"name": self.name, "lane": self.lane, "reasons": self.reasons, "steps": self.steps}


def check(m: dict) -> Verdict:
    v = Verdict(m["name"], "self_serve")
    data = set(m.get("data") or [])
    model = m.get("model") or {}
    dec = m.get("decision") or {}
    uses_model = model.get("provider") not in (None, "none")

    def lane(name: str, reason: str, step: str | None = None) -> None:
        if LANES.index(name) > LANES.index(v.lane):
            v.lane = name
        v.reasons.append(reason)
        if step and step not in v.steps:
            v.steps.append(step)

    if data & SPECIAL and uses_model:
        lane("blocked", "special-category data (health) would reach a model (GDPR Art. 9)")
    if dec.get("about_people") and dec.get("automated") and not dec.get("human_review"):
        lane("blocked", "decides about people with no human in the loop (GDPR Art. 22)")
    if "candidate" in data and uses_model and model.get("region") != "eu":
        lane("blocked", "candidate data to a model outside the EU without a transfer basis")
    if dec.get("about_people") or "performance" in data:
        lane("dpo_and_works_council", "evaluates or monitors employees: works council agreement (BetrVG §87(1) no. 6) and a DPIA",
             "DPIA with the DPO; works council agreement")
    if dec.get("about_people") and ("candidate" in data or "performance" in data) and uses_model:
        lane("dpo_and_works_council", "AI in hiring or performance evaluation is high-risk under the EU AI Act (Annex III)",
             "human oversight and logging per the AI Act")
    if set(m.get("writes") or []) & SYSTEMS_OF_RECORD:
        lane("people_tech_review", "writes to a system of record (HiBob or Ashby)", "People Tech review of field mapping and rollback")
    if data & SENSITIVE:
        lane("people_tech_review", f"handles {', '.join(sorted(data & SENSITIVE))}", "access limited to the owning team")
    if uses_model and model.get("provider") == "external_api":
        lane("people_tech_review", "calls a model outside the internal gateway", "route through the internal AI gateway")
    if "engagement_free_text" in data and int(m.get("min_group_size") or 0) < 5:
        lane("people_tech_review", "free-text results shown for groups smaller than 5 can identify people", "aggregate to groups of 5 or more")
    if "candidate" in data and int(m.get("retention_days") or 0) > 180:
        lane("people_tech_review", "candidate data kept longer than 6 months", "retention of 180 days or less")
    if int(m.get("tests") or 0) < 5:
        lane("people_tech_review", f"only {int(m.get('tests') or 0)} test cases", "at least 5 test cases with expected outputs")
    if v.lane == "self_serve":
        v.reasons.append("read-only or low-risk data, internal model or none")
    return v


def n8n_skeleton(m: dict) -> dict:
    """A starting n8n workflow: trigger, one read per system, the model call through the gateway, the review step."""
    nodes, conns = [], {}

    def node(name: str, typ: str, params: dict, pos: int) -> str:
        nodes.append({"name": name, "type": typ, "typeVersion": 1, "position": [pos * 260, 300], "parameters": params})
        return name

    trig = m.get("trigger", "manual")
    if trig.startswith("webhook"):
        prev = node("Trigger", "n8n-nodes-base.webhook", {"path": trig.split(" ", 1)[-1].replace(".", "-"), "httpMethod": "POST"}, 0)
    elif trig.startswith("schedule"):
        prev = node("Trigger", "n8n-nodes-base.scheduleTrigger", {"rule": {"interval": [{"field": "weeks" if "weekly" in trig else "months"}]}}, 0)
    else:
        prev = node("Trigger", "n8n-nodes-base.manualTrigger", {}, 0)
    pos = 1
    for sysname in m.get("systems") or []:
        cur = node(f"Read {sysname}", "n8n-nodes-base.httpRequest", {"url": f"={{{{$env.PIA_API}}}}/connectors/{sysname}", "method": "GET"}, pos)
        conns[prev] = {"main": [[{"node": cur, "type": "main", "index": 0}]]}
        prev, pos = cur, pos + 1
    if (m.get("model") or {}).get("provider") not in (None, "none"):
        cur = node("Model via AI gateway", "n8n-nodes-base.httpRequest", {"url": "={{$env.AI_GATEWAY}}/v1/messages", "method": "POST"}, pos)
        conns[prev] = {"main": [[{"node": cur, "type": "main", "index": 0}]]}
        prev, pos = cur, pos + 1
    review = (m.get("decision") or {}).get("human_review")
    if review:
        cur = node(f"Human review: {review}", "n8n-nodes-base.slack", {"operation": "sendAndWait", "message": f"Approve: {m['name']}"}, pos)
        conns[prev] = {"main": [[{"node": cur, "type": "main", "index": 0}]]}
        prev, pos = cur, pos + 1
    for target in m.get("writes") or []:
        cur = node(f"Write {target}", "n8n-nodes-base.httpRequest", {"url": f"={{{{$env.PIA_API}}}}/connectors/{target}", "method": "POST"}, pos)
        conns[prev] = {"main": [[{"node": cur, "type": "main", "index": 0}]]}
        prev, pos = cur, pos + 1
    return {"name": m["name"], "nodes": nodes, "connections": conns, "settings": {"executionOrder": "v1"}, "tags": [{"name": "builder-kit"}]}


def load(path: Path) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def review_all(path: Path, out_dir: Path | None = None) -> list[dict]:
    rows = []
    for m in load(path):
        v = check(m)
        rows.append(v.as_dict() | {"owner": m.get("owner"), "builder": m.get("builder")})
        if out_dir is not None and v.lane != "blocked":
            out_dir.mkdir(parents=True, exist_ok=True)
            slug = re.sub(r"[^a-z0-9]+", "-", m["name"].lower()).strip("-")
            (out_dir / f"{slug}.json").write_text(json.dumps(n8n_skeleton(m), indent=2) + "\n", encoding="utf-8")
    return rows
