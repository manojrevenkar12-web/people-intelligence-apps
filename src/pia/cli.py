from __future__ import annotations

import argparse
import json
import sys

from pia.paths import CONFIG, REPORTS, ROOT, eval_contract


def cmd_dev(a) -> None:
    from pia.lab import study
    r = study.run("dev", a.workers)
    for d, s in r["summary"].items():
        print(f"{d:11s} issue-days {s['issue_days']:7.0f}  hours {s['hours']:6.0f}  team MAE {s['workforce_team_mae']:.2f}  "
              f"rank corr {s['calibration_spearman']:.3f}")


def cmd_heldout(a) -> None:
    from pia.lab import lock, study
    if lock.LOCK.exists():
        sys.exit("held-out already ran (reports/heldout.lock). It runs once; see AGENTS.md.")
    study.run("heldout", a.workers)
    lock.write()
    print("held-out done and locked")


def cmd_builder(a) -> None:
    from pia.apps import builder
    rows = builder.review_all(CONFIG / "builder" / "requests.yml", ROOT / "n8n" / "generated")
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "builder.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    for r in rows:
        print(f"{r['lane']:22s} {r['name']}")


def cmd_report(a) -> None:
    from pia.lab import report
    report.write()


def cmd_check(a) -> None:
    from pia.lab import contract, lock
    problems = lock.check()
    p = REPORTS / "heldout.json"
    if p.exists():
        for r in contract.evaluate(json.loads(p.read_text()), eval_contract()):
            print(f"{'PASS' if r['passed'] else 'FAIL'} {r['id']}: {r['claim']} ({r['value']} vs {r['against']})")
            if not r["passed"]:
                problems.append(f"contract {r['id']} failed")
    for x in problems:
        print("PROBLEM", x)
    sys.exit(1 if problems else 0)


def cmd_sync(a) -> None:
    """Run the nightly sync once against the mock vendors, in process, and print what it found."""
    import os
    os.environ.setdefault("PIA_DB", a.db)
    from fastapi.testclient import TestClient

    from pia.api import app
    c = TestClient(app)
    print(json.dumps(c.post("/sync/run", params={"as_of": a.date}).json(), indent=1))


def cmd_serve(a) -> None:
    import uvicorn
    uvicorn.run("pia.api:app", host="0.0.0.0", port=a.port)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="pia", description="People Intelligence Apps")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("dev", cmd_dev), ("heldout", cmd_heldout)):
        s = sub.add_parser(name)
        s.add_argument("--workers", type=int, default=2)
        s.set_defaults(fn=fn)
    sub.add_parser("builder", help="check the builder intake and write n8n skeletons").set_defaults(fn=cmd_builder)
    sub.add_parser("report", help="regenerate README, roadmap and console data").set_defaults(fn=cmd_report)
    sub.add_parser("check", help="eval contract + lock (CI)").set_defaults(fn=cmd_check)
    s = sub.add_parser("sync", help="one nightly sync against the mock vendors")
    s.add_argument("--date", default="2026-09-30")
    s.add_argument("--db", default="sqlite:///data/people.sqlite")
    s.set_defaults(fn=cmd_sync)
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=8000)
    s.set_defaults(fn=cmd_serve)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
