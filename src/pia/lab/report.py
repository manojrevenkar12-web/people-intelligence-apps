"""Write README.md, docs/product/roadmap.md and the console's data from the committed reports. Never edit those by hand."""
# ruff: noqa: E501  (markdown table rows read better on one line)
from __future__ import annotations

import json

import yaml

from pia.apps import roadmap
from pia.lab.contract import evaluate
from pia.lab.sim import DESIGNS
from pia.paths import CONFIG, REPORTS, ROOT, WEB_DATA, apps_config, eval_contract

KIND = {"hire_not_in_hris": "Hire with no HiBob record after the start date", "start_date_mismatch": "HiBob start date differs from the signed offer",
        "leaver_still_active": "Leaver still active after the last day", "manager_not_reassigned": "Reports still point to a manager who left",
        "duplicate_after_transfer": "Two active records after a cross-entity transfer", "orphan_requisition": "Approved requisition, no job opened",
        "unbudgeted_job": "Job open without an approved requisition", "stale_survey_mapping": "Survey segment still uses a pre-reorg team name",
        "wrong_manager_assigned": "Wrong (but active) manager on a new hire"}
LANES = {"self_serve": "Self-serve", "people_tech_review": "People Tech review", "dpo_and_works_council": "DPO and works council", "blocked": "Blocked"}


def load(name: str) -> dict | list | None:
    p = REPORTS / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def n(x, d: int = 0) -> str:
    return "n/a" if x is None else f"{x:,.{d}f}"


def eur(x) -> str:
    return "n/a" if x is None else f"{'−' if x < 0 else ''}€{abs(x):,.0f}"


def pct(x, d: int = 0) -> str:
    return "n/a" if x is None else f"{100 * x:.{d}f}%"


def dashboard(r: dict) -> str:
    s = r["summary"]
    rows = ["| | " + " | ".join(s[d]["label"] for d in DESIGNS) + " |", "|---|" + "---:|" * len(DESIGNS)]

    def row(label, f):
        rows.append(f"| {label} | " + " | ".join(f(s[d]) for d in DESIGNS) + " |")

    row("People-data issue-days in the year", lambda x: n(x["issue_days"]))
    row("Days a data error stays wrong, on average", lambda x: n(x["days_per_defect"], 1))
    row("Errors still open at year end", lambda x: n(x["open_at_year_end"], 1))
    row("Cost of those issue-days (assumed rates)", lambda x: eur(x["issue_eur"]))
    row("False alarms reviewed", lambda x: n(x["false_alarms"], 1))
    row("People Ops and FP&A hours on this work per year", lambda x: n(x["hours"]))
    row("Quarter-end headcount error per team (heads)", lambda x: n(x["workforce_team_mae"], 2))
    row("Quarter-end headcount error per entity (heads)", lambda x: n(x["workforce_entity_error"], 1))
    row("Ratings vs true performance (rank correlation)", lambda x: n(x["calibration_spearman"], 3))
    row("Promotion-ready list that is right", lambda x: pct(x["promotion_precision"]))
    row("Reviews sent to the calibration committee", lambda x: n(x["committee_cases"]))
    return "\n".join(rows)


def by_kind(r: dict) -> str:
    sq, ai = r["summary"]["status_quo"]["by_kind"], r["summary"]["apps_ai"]["by_kind"]
    out = ["| Data error | Per year | Caught by a nightly check | Issue-days, status quo | Issue-days, apps |", "|---|---:|---:|---:|---:|"]
    for k, lab in KIND.items():
        if k not in sq:
            continue
        out.append(f"| {lab} | {n(sq[k]['defects'], 1)} | {n(ai[k]['caught_by_check'], 1)} | {n(sq[k]['issue_days'])} | {n(ai[k]['issue_days'])} |")
    return "\n".join(out)


def org_table(r: dict) -> str:
    b, a = r["org"]["before"], r["org"]["after"]
    rows = [("Managers", "managers", 1), ("Managers with one or two reports", "managers_with_1_or_2", 1), ("Managers with more than ten", "managers_over_10", 1),
            ("Median span", "span_median", 1), ("Deepest reporting line (layers)", "layers_max", 1), ("Top-level people without a manager in HiBob", "top_level_roots", 1)]
    out = ["| At year end | As is | Integrated |", "|---|---:|---:|"]
    out += [f"| {lab} | {n(b[k], d)} | {n(a[k], d)} |" for lab, k, d in rows]
    return "\n".join(out)


def builder_table(rows: list[dict]) -> str:
    out = ["| Workflow a People colleague wants to build | Lane | Why |", "|---|---|---|"]
    for r in rows:
        out.append(f"| {r['name']} | {LANES[r['lane']]} | {'; '.join(r['reasons'])} |")
    return "\n".join(out)


def roadmap_rows(r: dict) -> list[dict]:
    intake = yaml.safe_load((CONFIG / "intake.yml").read_text(encoding="utf-8"))
    summary = r["summary"] | {"_hires": r["world"]["hires"], "_leavers": r["world"]["leavers"]}
    return roadmap.plan(intake, summary, apps_config()["money"]["people_ops_hour_eur"])


def roadmap_table(rows: list[dict]) -> str:
    out = ["| Rank | Product | Value per year | RICE | Build, 3 years | Buy, 3 years | Choice | Pays back in 3 years |", "|---:|---|---:|---:|---:|---:|---|---|"]
    for i, x in enumerate(rows, 1):
        out.append(f"| {i} | {x['name']} | {eur(x['value_eur_per_year'])} | {x['rice']} | {eur(x['build_3y_eur'])} | "
                   f"{eur(x['buy_3y_eur']) if x['buy_3y_eur'] is not None else 'nothing to buy'} | {x['choice']} | {'yes' if x['pays_back'] else 'no'} |")
    return "\n".join(out)


def write() -> None:
    dev, h, b = load("dev"), load("heldout"), load("builder")
    tpl = (ROOT / "docs" / "README.template.md").read_text(encoding="utf-8")
    shot = "![People Intelligence console](docs/console.png)" if (ROOT / "docs" / "console.png").exists() else ""
    tpl = tpl.replace("{{SCREENSHOT}}", shot)
    if not (dev and h):
        (ROOT / "README.md").write_text(tpl.replace("{{RESULTS}}", "_No held-out results yet: run `pia dev`, `pia heldout`, `pia report`._"), encoding="utf-8")
        return
    s = h["summary"]
    checks = evaluate(h, eval_contract())
    rm = roadmap_rows(h)
    sq, ai, ru = s["status_quo"], s["apps_ai"], s["apps_rules"]
    lines = [
        "## Results dashboard (held-out, generated)",
        "",
        f"Held-out: **{len(h['seeds'])} simulated years** (seeds {', '.join(map(str, h['seeds']))}) of a group of about {n(h['world']['people_end'])} people "
        f"across four legal entities, run once and locked. Settings were chosen on {len(dev['seeds'])} dev years. Every number is measured against the "
        "simulation's truth, which none of the apps can see.",
        "",
        "| | |",
        "|---|---|",
        f"| People-data issue-days | **{n(sq['issue_days'])} → {n(ai['issue_days'])}** a year ({pct(1 - ai['issue_days'] / sq['issue_days'])} fewer) |",
        f"| Days an error stays wrong | {n(sq['days_per_defect'], 1)} → {n(ai['days_per_defect'], 1)} |",
        f"| People Ops and FP&A time on this work | **{n(sq['hours'])} → {n(ai['hours'])} hours** a year |",
        f"| Nightly checks | catch {pct(h['checks']['recall'])} of the errors they cover; {pct(h['checks']['precision'])} of what they flag is a real error |",
        f"| Quarter-end headcount per team | off by {n(sq['workforce_team_mae'], 2)} → {n(ai['workforce_team_mae'], 2)} heads |",
        f"| Whole-group headcount at quarter end | off by {n(sq['workforce_group_error'], 1)} heads with the plan, {n(ai['workforce_group_error'], 1)} with the funnel: "
        "the plan's team misses partly cancel, so the funnel wins per team but not on the group total |",
        f"| Ratings vs true performance | {n(sq['calibration_spearman'], 3)} raw, {n(ru['calibration_spearman'], 3)} per-manager rescaling, **{n(ai['calibration_spearman'], 3)}** with the evidence assistant |",
        f"| Promotion-ready list that is right | {pct(sq['promotion_precision'])} → {pct(ai['promotion_precision'])} |",
        f"| Builder kit | {len(b or [])} requested workflows sorted into lanes; {sum(1 for x in (b or []) if x['lane'] == 'blocked')} blocked with the legal reason |",
        f"| Eval contract | {sum(c['passed'] for c in checks)} of {len(checks)} checks pass |",
        "",
        "### Every design on the held-out years",
        "",
        dashboard(h),
        "",
        "### Which errors the nightly checks catch",
        "",
        by_kind(h),
        "",
        "A wrong manager who is still active looks right to every system, so no check sees it; it is found as before, when someone notices.",
        "",
        "### Review calibration",
        "",
        f"The offline evidence reader weighs {pct(h['reader_accuracy'])} of review statements exactly right (managers use verbs it does not know). "
        f"Even so, estimating each manager's leniency from their own reports' evidence moves fewer ratings ({n(ai['ratings_changed'])} a year) than "
        f"rescaling every manager to the company spread ({n(ru['ratings_changed'])}), and it does not punish a team that is genuinely strong. "
        f"{n(ai['committee_cases'])} reviews a year go to the committee with the reason; no rating changes without a person seeing why.",
        "",
        "### Org design: integrating the acquired companies (what-if at year end)",
        "",
        org_table(h),
        "",
        "### Builder kit: what People colleagues asked to build",
        "",
        builder_table(b or []),
        "",
        "### Roadmap and build-vs-buy (from the measured value)",
        "",
        roadmap_table(rm),
        "",
        "Value is the held-out saving at €55 per People Ops hour plus avoided issue-days at the assumed daily costs in `config/apps.yml`. "
        "Vendor prices are category assumptions in `config/intake.yml`, not quotes.",
        "",
        "### Eval contract",
        "",
        "| Check | Owner | Claim | Value | Against | |",
        "|---|---|---|---:|---:|---|",
        *[f"| {c['id']} | {c['owner']} | {c['claim']} | {n(c['value'], 3) if isinstance(c['value'], float) else c['value']} | "
          f"{n(c['against'], 3) if isinstance(c['against'], float) else c['against']} | {'pass' if c['passed'] else '**fail**'} |" for c in checks],
        "",
        "### Dev years (where settings were chosen)",
        "",
        dashboard(dev),
    ]
    (ROOT / "README.md").write_text(tpl.replace("{{RESULTS}}", "\n".join(lines)), encoding="utf-8")
    (ROOT / "docs" / "product" / "roadmap.md").write_text(
        "# People products roadmap (generated by `pia report`)\n\nRanked by RICE: reach per quarter × impact × confidence / build weeks. "
        "Impact comes from the measured yearly value: 3 above €50k, 2 above €20k, 1 above €8k, 0.5 above zero, 0.25 when it is not measured.\n\n"
        + roadmap_table(rm) + "\n\n" + "\n".join(f"- **{x['name']}**: buy category: {x['buy_category']}." for x in rm) + "\n", encoding="utf-8")
    web = {"generated_from": "reports/heldout.json", "seeds": h["seeds"], "world": h["world"], "designs": DESIGNS, "summary": s, "checks": h["checks"],
           "reader_accuracy": h["reader_accuracy"], "org": h["org"], "builder": b or [], "roadmap": rm, "contract": checks,
           "quarters": h["quarters"], "kinds": KIND, "dev_summary": dev["summary"]}
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    (WEB_DATA / "report.json").write_text(json.dumps(web, indent=1) + "\n", encoding="utf-8")
