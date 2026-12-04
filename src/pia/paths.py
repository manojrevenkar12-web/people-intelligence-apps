from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config"
REPORTS = Path(os.environ.get("PIA_REPORTS", ROOT / "reports"))
WEB_DATA = ROOT / "web" / "public" / "data"


def _yaml(name: str) -> dict:
    return yaml.safe_load((CONFIG / name).read_text(encoding="utf-8"))


@lru_cache
def world_config() -> dict:
    return _yaml("world.yml")


@lru_cache
def apps_config() -> dict:
    return _yaml("apps.yml")


def eval_contract() -> dict:
    return _yaml("evals.yml")
