"""One simulated year per seed, measured three ways on the same world.

- ``status_quo``: no sync. Data errors are found by monthly payroll checks, a quarterly audit, or someone noticing;
  the workforce plan is the FP&A spreadsheet; ratings are calibrated by committee from the raw scores.
- ``apps_rules``: nightly sync of HiBob, Ashby, Peakon and the FP&A plan into one model with integrity checks; the
  funnel workforce forecast; ratings rescaled per manager (z-scores).
- ``apps_ai``: the same, with the review-evidence assistant calibrating ratings and routing gaps to the committee.

Every number is measured against the world's truth, which none of the apps can see.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np

from pia.apps import calibration, integrity, orgdesign, workforce
from pia.connectors.normalise import model
from pia.paths import apps_config, world_config
from pia.systems.views import all_payloads
from pia.world.company import World, build, quarter_end, quarter_start

DESIGNS = ["status_quo", "apps_rules", "apps_ai"]
LABELS = {"status_quo": "Status quo (spreadsheets, payroll checks, quarterly audit)", "apps_rules": "People apps, rules only",
          "apps_ai": "People apps with the AI review assistant"}
RULE_OF = {"hire_not_in_hris": "hire_without_hris", "start_date_mismatch": "start_date_mismatch", "agreed_start_change": "start_date_mismatch",
           "leaver_still_active": "leaver_still_employed", "manager_not_reassigned": "manager_inactive",
           "duplicate_after_transfer": "duplicate_active_record", "orphan_requisition": "orphan_requisition", "unbudgeted_job": "unbudgeted_job",
           "stale_survey_mapping": "survey_segment_unknown", "wrong_manager_assigned": None}


def key_of(w: World, kind: str, ref: str) -> str:
    if kind == "hire_not_in_hris":
        return next(j.offer_id for j in w.jobs.values() if j.hire_pid == ref)
    if kind in ("start_date_mismatch", "agreed_start_change", "leaver_still_active", "manager_not_reassigned", "wrong_manager_assigned"):
        return w.people[ref].hibob_id or ref
    if kind == "duplicate_after_transfer":
        return w.people[ref].personal_email
    if kind == "stale_survey_mapping":
        return w.teams[ref].name
    return ref


def status_quo_found(w: World, kind: str, day: date, rng) -> date | None:
    sq = world_config()["status_quo"]
    cands = []
    p = sq["payroll_check_finds"].get(kind)
    m = date(day.year, day.month, 28)
    if p:
        while m <= w.year_end + timedelta(days=90):
            if m >= day and rng.random() < p:
                cands.append(m)
                break
            m = date(m.year + (m.month == 12), m.month % 12 + 1, 28)
    q = quarter_end(day)
    while q <= w.year_end + timedelta(days=90):
        if rng.random() < sq["quarterly_audit_finds"]:
            cands.append(q)
            break
        q = quarter_end(q + timedelta(days=1))
    mean = sq["noticed_by_people_mean_days"].get(kind)
    if mean:
        cands.append(day + timedelta(days=int(rng.exponential(mean))))
    return min(cands) if cands else None


def detect(w: World) -> tuple[dict, list[dict], dict]:
    """Run the nightly sync and checks for every day of the year. Returns the first day each (rule, key) was flagged,
    the pipeline snapshots kept for the workforce forecast, and the synced tables at each quarter start and end."""
    go = date.fromisoformat(apps_config()["go_live"])
    first: dict = {}
    snaps: list[dict] = []
    tables: dict = {}
    snap_days = set(apps_config()["workforce"]["snapshot_days"])
    day = w.start
    while day <= w.year_end:
        need_check = day >= go
        need_snap = day.day in snap_days
        is_q = day == quarter_start(day) or day == quarter_end(day)
        if need_check or need_snap or is_q:
            t = model(all_payloads(w, day))
            if need_snap:
                snaps += workforce.snapshot(t, day, quarter_end(day))
            if is_q:
                tables[day] = t
            if need_check:
                for i in integrity.check(t, day):
                    first.setdefault((i.rule, i.key), (day, i))
        day += timedelta(days=1)
    return first, snaps, tables


def run(seed: int) -> dict:
    w = build(seed)
    cfg, ac = world_config(), apps_config()
    rng = np.random.default_rng(seed + 7_000)
    go = date.fromisoformat(ac["go_live"])
    first, snaps, tables = detect(w)
    y0, y1 = w.year_start, w.year_end

    # ---- integrity: when each real defect was found and fixed, per design
    defects = []
    for dft in w.defects:
        rule = RULE_OF.get(dft.kind)
        key = key_of(w, dft.kind, dft.ref)
        sq = status_quo_found(w, dft.kind, dft.day, rng)
        flag = first.get((rule, key)) if rule else None
        # a check can fire a day or two before the defect's recorded day (e.g. on the last working day); more than a
        # week earlier means the flag was about something else
        app_day = max(flag[0], dft.day) if flag and flag[0] >= go and flag[0] >= dft.day - timedelta(days=7) else None
        defects.append({"kind": dft.kind, "key": key, "day": dft.day, "benign": dft.benign, "sq_found": sq,
                        "app_found": app_day, "sq_fix": rng.exponential(cfg["status_quo"]["fix_days_mean"]), "app_fix": rng.exponential(ac["fix_days_mean"])})
    real_keys = {(RULE_OF[d["kind"]], d["key"]) for d in defects if not d["benign"] and RULE_OF.get(d["kind"])}
    false_flags = [(r, k) for (r, k), (day, _) in first.items() if (r, k) not in real_keys]

    def issue_days(found_key: str, fix_key: str) -> dict:
        out = {"issue_days": 0.0, "open_at_year_end": 0, "found": 0, "defects": 0, "by_kind": {}, "eur": 0.0}
        money = ac["money"]["issue_day_eur"]
        for dd in defects:
            if dd["benign"]:
                continue
            found = dd[found_key]
            if found_key == "app_found":
                found = min([x for x in (dd["app_found"], dd["sq_found"]) if x], default=None)
            fixed = found + timedelta(days=round(dd[fix_key])) if found else None
            lo, hi = max(dd["day"], y0), min(fixed or (y1 + timedelta(days=1)), y1 + timedelta(days=1))
            days = max(0, (hi - lo).days)
            if dd["day"] > y1 or (fixed and fixed < y0):
                continue
            out["defects"] += 1
            out["found"] += int(found is not None and found <= y1)
            out["open_at_year_end"] += int(fixed is None or fixed > y1)
            out["issue_days"] += days
            out["eur"] += days * money.get(dd["kind"], 0)
            k = out["by_kind"].setdefault(dd["kind"], {"defects": 0, "issue_days": 0, "caught_by_check": 0})
            k["defects"] += 1
            k["issue_days"] += days
            k["caught_by_check"] += int(dd["app_found"] is not None)
        return out

    sq_int = issue_days("sq_found", "sq_fix")
    app_int = issue_days("app_found", "app_fix")
    in_year = [dd for dd in defects if not dd["benign"] and dd["day"] <= y1 and RULE_OF.get(dd["kind"])]
    checkable = [dd for dd in in_year if (dd["day"] >= y0 or dd["sq_found"] is None or dd["sq_found"] >= y0)]
    caught = sum(1 for dd in checkable if dd["app_found"])
    flagged_keys = {(r, k) for (r, k) in first}
    tp = len(flagged_keys) - len(false_flags)
    precision = tp / len(flagged_keys) if flagged_keys else 0.0
    recall = caught / len(checkable) if checkable else 0.0
    benign = sum(1 for dd in defects if dd["benign"] and (RULE_OF[dd["kind"]], dd["key"]) in first)

    # ---- workforce: forecast each 2026 quarter end from its start
    outcomes = {j.jid: (j.actual_start if j.outcome == "hired" and j.employment == "employee" else None) for j in w.jobs.values()}
    wf = {"plan": [], "funnel": []}
    for q in (date(w.year, 1, 1), date(w.year, 4, 1), date(w.year, 7, 1), date(w.year, 10, 1)):
        qe = quarter_end(q)
        hist = [s for s in snaps if date.fromisoformat(s["quarter_end"]) < q]
        rates = workforce.learn(hist, outcomes)
        unseen = _unseen_leaver_rate(tables, q)
        t = tables[q]
        names = {w.team_name(tid, q): tid for tid in w.teams}
        for method in ("plan", "funnel"):
            f = workforce.forecast(t, q, qe, method, rates, unseen)
            errs, ent_f, ent_t = [], {}, {}
            for name, tid in names.items():
                truth = w.headcount(qe, tid)
                est = f.get(name, 0.0)
                errs.append(abs(est - truth))
                ent = w.teams[tid].entity
                ent_f[ent] = ent_f.get(ent, 0) + est
                ent_t[ent] = ent_t.get(ent, 0) + truth
            wf[method].append({"quarter": q.isoformat(), "team_mae": float(np.mean(errs)),
                               "entity_abs_error": float(np.mean([abs(ent_f[e] - ent_t[e]) for e in ent_t])),
                               "group_error": float(sum(ent_f.values()) - sum(ent_t.values())), "group_truth": int(sum(ent_t.values()))})

    # ---- calibration, per review cycle
    cal = {}
    rc = cfg["reviews"]
    for method in ("raw", "zscore", "evidence"):
        rows = []
        for cyc in rc["days"]:
            rv = [r for r in w.reviews if r["cycle"] == cyc]
            res = calibration.calibrate(rv, method, ac["calibration"]["flag_gap"], ac["calibration"]["shrink"], ac["calibration"]["reader"])
            rows.append(calibration.quality(res, rc["promotion_top_share"]))
        cal[method] = {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}
        cal[method]["reviews"] = int(sum(r["reviews"] for r in rows))
        cal[method]["flagged"] = int(sum(r["flagged"] for r in rows))
        cal[method]["changed"] = int(sum(r["changed"] for r in rows))
    reader = float(np.mean([calibration.reader_accuracy([r for r in w.reviews if r["cycle"] == c]) for c in rc["days"]]))

    # ---- org design at year end: as is, and with the acquired companies integrated
    person = tables[quarter_end(date(w.year, 10, 1))]["person"]
    before = orgdesign.stats(person)
    mgr, reps = orgdesign.integrate(person)
    after = orgdesign.stats(person, mgr, reps)

    # ---- People Ops and FP&A time
    hires = sum(1 for p in w.people.values() if p.employment == "employee" and y0 <= p.start <= y1 and p.duplicate_of is None)
    leavers = sum(1 for p in w.people.values() if p.end and y0 <= p.end <= y1)
    mins = cfg["work_minutes"]

    def hours(mode: str, issues: int, false_alarms: int, reviews: int, flagged: int) -> float:
        m = 0.0
        m += hires * mins["hris_entry_per_hire"][mode] + leavers * mins["hris_exit_per_leaver"][mode]
        m += 12 * mins["monthly_reconciliation"][mode] + 4 * mins["quarterly_audit"][mode] + 12 * mins["workforce_report_monthly"][mode]
        m += (issues + false_alarms) * mins["per_issue_handled"][mode]
        m += reviews * mins["calibration_per_person"][mode] + flagged * mins["calibration_flagged_case"][mode]
        return m / 60

    flags_in_year = len([1 for (r, k), (day, _) in first.items()])
    results = {}
    for dname in DESIGNS:
        integ = sq_int if dname == "status_quo" else app_int
        fc = wf["plan"] if dname == "status_quo" else wf["funnel"]
        cm = {"status_quo": "raw", "apps_rules": "zscore", "apps_ai": "evidence"}[dname]
        mode = "manual" if dname == "status_quo" else "apps"
        fa = 0 if dname == "status_quo" else len(false_flags)
        results[dname] = {
            "integrity": integ, "false_alarms": fa,
            "workforce": {"team_mae": float(np.mean([x["team_mae"] for x in fc])), "entity_abs_error": float(np.mean([x["entity_abs_error"] for x in fc])),
                          "group_abs_error": float(np.mean([abs(x["group_error"]) for x in fc])), "quarters": fc},
            "calibration": cal[cm] | {"method": cm},
            "hours": hours(mode, integ["found"], fa, cal[cm]["reviews"], cal[cm]["flagged"] if dname == "apps_ai" else 0),
        }
    return {"seed": seed, "designs": results, "checks": {"precision": precision, "recall": recall, "flags": flags_in_year, "false_flags": len(false_flags),
                                                          "benign_flagged": benign},
            "reader_accuracy": reader, "org": {"before": before, "after": after}, "hires": hires, "leavers": leavers,
            "people_end": w.headcount(y1)}


def _unseen_leaver_rate(tables: dict, q: date) -> float:
    """Per head and quarter: leavers whose exit was not yet in HiBob at the quarter start, seen in past quarters."""
    rates = []
    for qs in sorted(d for d in tables if d == quarter_start(d) and d < q):
        qe = quarter_end(qs)
        if qe not in tables or qe >= q:
            continue
        a, b = tables[qs]["person"], tables[qe]["person"]
        known = set(a.loc[a["termination_date"].notna(), "hibob_id"])
        later = b[b["termination_date"].notna() & ~b["hibob_id"].isin(known)]
        lo, hi = qs.isoformat(), qe.isoformat()
        left = later[(later["termination_date"] > lo) & (later["termination_date"] <= hi)]
        hc = int((a["status"] == "employed").sum())
        if hc:
            rates.append(len(left) / hc)
    return float(np.mean(rates)) if rates else 0.0
