"""Run every seed of a set, summarise per design, and write reports/dev.json or reports/heldout.json."""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime

import numpy as np

from pia.lab import sim
from pia.paths import REPORTS, world_config


def _mean(xs):
    return float(np.mean(xs)) if xs else 0.0


def summarise(runs: list[dict]) -> dict:
    out = {"seeds": [r["seed"] for r in runs], "designs": sim.DESIGNS, "labels": sim.LABELS, "summary": {}}
    for d in sim.DESIGNS:
        rs = [r["designs"][d] for r in runs]
        kinds = sorted({k for r in rs for k in r["integrity"]["by_kind"]})
        out["summary"][d] = {
            "label": sim.LABELS[d],
            "issue_days": _mean([r["integrity"]["issue_days"] for r in rs]),
            "issue_eur": _mean([r["integrity"]["eur"] for r in rs]),
            "defects": _mean([r["integrity"]["defects"] for r in rs]),
            "open_at_year_end": _mean([r["integrity"]["open_at_year_end"] for r in rs]),
            "days_per_defect": _mean([r["integrity"]["issue_days"] / max(r["integrity"]["defects"], 1) for r in rs]),
            "false_alarms": _mean([r["false_alarms"] for r in rs]),
            "by_kind": {k: {"defects": _mean([r["integrity"]["by_kind"].get(k, {}).get("defects", 0) for r in rs]),
                            "issue_days": _mean([r["integrity"]["by_kind"].get(k, {}).get("issue_days", 0) for r in rs]),
                            "caught_by_check": _mean([r["integrity"]["by_kind"].get(k, {}).get("caught_by_check", 0) for r in rs])} for k in kinds},
            "workforce_team_mae": _mean([r["workforce"]["team_mae"] for r in rs]),
            "workforce_entity_error": _mean([r["workforce"]["entity_abs_error"] for r in rs]),
            "workforce_group_error": _mean([r["workforce"]["group_abs_error"] for r in rs]),
            "calibration_spearman": _mean([r["calibration"]["spearman"] for r in rs]),
            "promotion_precision": _mean([r["calibration"]["promotion_precision"] for r in rs]),
            "ratings_changed": _mean([r["calibration"]["changed"] for r in rs]),
            "committee_cases": _mean([r["calibration"]["flagged"] for r in rs]),
            "reviews": _mean([r["calibration"]["reviews"] for r in rs]),
            "hours": _mean([r["hours"] for r in rs]),
        }
    out["checks"] = {k: _mean([r["checks"][k] for r in runs]) for k in runs[0]["checks"]}
    out["reader_accuracy"] = _mean([r["reader_accuracy"] for r in runs])
    out["org"] = {s: {k: _mean([r["org"][s][k] for r in runs]) for k in runs[0]["org"][s]} for s in ("before", "after")}
    out["world"] = {"people_end": _mean([r["people_end"] for r in runs]), "hires": _mean([r["hires"] for r in runs]),
                    "leavers": _mean([r["leavers"] for r in runs])}
    out["per_seed"] = [{"seed": r["seed"], **{d: {"issue_days": r["designs"][d]["integrity"]["issue_days"], "hours": r["designs"][d]["hours"],
                                                  "team_mae": r["designs"][d]["workforce"]["team_mae"],
                                                  "spearman": r["designs"][d]["calibration"]["spearman"]} for d in sim.DESIGNS}} for r in runs]
    out["quarters"] = {d: [[q for q in r["designs"][d]["workforce"]["quarters"]] for r in runs] for d in ("status_quo", "apps_ai")}
    return out


def run(which: str, workers: int = 2) -> dict:
    seeds = world_config()["dev_seeds" if which == "dev" else "heldout_seeds"]
    with ProcessPoolExecutor(workers) as pool:
        runs = list(pool.map(sim.run, seeds))
    out = summarise(runs) | {"set": which, "run_at": datetime.now(UTC).isoformat(timespec="seconds")}
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / f"{which}.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
    return out
