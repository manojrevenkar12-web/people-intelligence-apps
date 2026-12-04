"""The held-out run happens once. ``pia heldout`` refuses to run when the lock exists; the lock records hashes of the
held-out report and of every file that decides behaviour, and CI checks them."""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from pia.paths import CONFIG, REPORTS, ROOT

LOCK = REPORTS / "heldout.lock"


def decision_files() -> list[Path]:
    src = ROOT / "src" / "pia"
    return [CONFIG / "world.yml", CONFIG / "apps.yml", CONFIG / "evals.yml",
            *sorted((src / "world").glob("*.py")), *sorted((src / "systems").glob("*.py")), *sorted((src / "connectors").glob("*.py")),
            *sorted((src / "apps").glob("*.py")), src / "lab" / "sim.py", src / "lab" / "study.py"]


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write() -> dict:
    lock = {"locked_at": datetime.now(UTC).isoformat(timespec="seconds"), "report": _sha(REPORTS / "heldout.json"),
            "decision_files": {_rel(p): _sha(p) for p in decision_files()}}
    LOCK.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    return lock


def check() -> list[str]:
    if not LOCK.exists():
        return []
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    out = []
    if _sha(REPORTS / "heldout.json") != lock["report"]:
        out.append("reports/heldout.json changed after the held-out run")
    for rel, h in lock["decision_files"].items():
        p = Path(rel) if Path(rel).is_absolute() else ROOT / rel
        if not p.exists() or _sha(p) != h:
            out.append(f"{rel} changed after the held-out run")
    for extra in sorted({_rel(p) for p in decision_files()} - set(lock["decision_files"])):
        out.append(f"{extra} was added after the held-out run")
    return out
