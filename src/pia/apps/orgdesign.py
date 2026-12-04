"""Org design: spans, layers and what-ifs on the HiBob reporting lines.

After three acquisitions a group carries three org shapes. The what-ifs here answer the questions a People leader
asks before an integration: how many layers sit between the CEO and the front line, how many managers lead one or
two people, and what changes if the acquired companies' functions report into the group's function heads.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd


def tree(person: pd.DataFrame) -> tuple[dict, dict]:
    emp = person[person["status"] == "employed"]
    ids = set(emp["hibob_id"])
    mgr = {r["hibob_id"]: (r["manager_hibob_id"] if r["manager_hibob_id"] in ids else None) for _, r in emp.iterrows()}
    reports = defaultdict(list)
    for p, m in mgr.items():
        if m:
            reports[m].append(p)
    return mgr, reports


def _depth(p: str, mgr: dict, cache: dict) -> int:
    if p in cache:
        return cache[p]
    seen, cur, n = set(), p, 1
    while mgr.get(cur) and cur not in seen:
        seen.add(cur)
        cur = mgr[cur]
        n += 1
    cache[p] = n
    return n


def stats(person: pd.DataFrame, mgr: dict | None = None, reports: dict | None = None) -> dict:
    if mgr is None or reports is None:
        mgr, reports = tree(person)
    cache: dict = {}
    depths = [_depth(p, mgr, cache) for p in mgr]
    spans = [len(v) for v in reports.values()]
    roots = [p for p, m in mgr.items() if m is None]
    return {"people": len(mgr), "managers": len(spans), "span_median": float(np.median(spans)) if spans else 0.0,
            "span_mean": float(np.mean(spans)) if spans else 0.0, "managers_with_1_or_2": int(sum(1 for s in spans if s <= 2)),
            "managers_over_10": int(sum(1 for s in spans if s > 10)), "layers_max": int(max(depths)) if depths else 0,
            "layers_median": float(np.median(depths)) if depths else 0.0, "top_level_roots": len(roots)}


def by_entity(person: pd.DataFrame) -> dict:
    return {e: stats(g) for e, g in person[person["status"] == "employed"].groupby("legal_entity")}


def integrate(person: pd.DataFrame, group_root_entity: str = "core_de") -> tuple[dict, dict]:
    """What-if: each acquired entity's function heads report to the group's head of the same function, the acquired
    CEOs report to the group CEO, and managers with one direct report hand that person to their own manager."""
    mgr, _ = tree(person)
    emp = person[person["status"] == "employed"].set_index("hibob_id")
    func = {}
    for p in mgr:
        dept = str(emp.at[p, "department"])
        func[p] = dept.split(" ")[0] if dept else ""
    group_ceo = next((p for p, m in mgr.items() if m is None and emp.at[p, "legal_entity"] == group_root_entity), None)
    heads = {}
    for p, m in mgr.items():
        if emp.at[p, "legal_entity"] == group_root_entity and m == group_ceo:
            heads[func[p]] = p
    new = dict(mgr)
    for p, m in mgr.items():
        ent = emp.at[p, "legal_entity"]
        if ent == group_root_entity:
            continue
        if m is None and group_ceo:
            new[p] = group_ceo                                  # acquired CEO joins the group leadership
        elif m is not None and mgr.get(m) is None and func.get(p) in heads:
            new[p] = heads[func[p]]                             # acquired function head reports to the group function head
    reports = defaultdict(list)
    for p, m in new.items():
        if m:
            reports[m].append(p)
    for m, rs in list(reports.items()):
        if len(rs) == 1 and new.get(m):
            only = rs[0]
            new[only] = new[m]
            reports[new[m]].append(only)
            reports[m] = []
    reports = {m: rs for m, rs in reports.items() if rs}
    return new, reports
