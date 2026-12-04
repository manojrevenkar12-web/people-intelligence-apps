"""The people model in SQL: PostgreSQL in deployment, SQLite for local runs and tests (same tables, ``schema.sql``).

Each sync replaces the model tables in one transaction and upserts issues by (rule, key): an issue keeps the day it
was first seen, and is marked resolved the first sync it no longer appears.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

SCHEMA = Path(__file__).with_name("schema.sql")


class Store:
    def __init__(self, url: str = "sqlite:///data/people.sqlite") -> None:
        if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
            Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(url)
        with self.engine.begin() as c:
            for stmt in SCHEMA.read_text(encoding="utf-8").split(";"):
                if stmt.strip():
                    c.execute(text(stmt))

    def write_model(self, tables: dict[str, pd.DataFrame]) -> None:
        with self.engine.begin() as c:
            for name, df in tables.items():
                c.execute(text(f"delete from {name}"))
                if len(df):
                    df.astype(object).where(df.notna(), None).to_sql(name, c, if_exists="append", index=False)

    def upsert_issues(self, issues: list, today: date) -> dict:
        seen = {(i.rule, i.key) for i in issues}
        with self.engine.begin() as c:
            rows = c.execute(text("select rule, key, status from issue")).fetchall()
            known = {(r[0], r[1]): r[2] for r in rows}
            new = 0
            for i in issues:
                if (i.rule, i.key) not in known:
                    c.execute(text("insert into issue (rule, key, legal_entity, detail, owner, fix, severity, first_seen, last_seen, status) "
                                   "values (:rule, :key, :legal_entity, :detail, :owner, :fix, :severity, :d, :d, 'open')"),
                              i.as_dict() | {"d": today.isoformat()})
                    new += 1
                else:
                    c.execute(text("update issue set last_seen = :d, detail = :detail, status = 'open' where rule = :rule and key = :key"),
                              {"d": today.isoformat(), "detail": i.detail, "rule": i.rule, "key": i.key})
            resolved = 0
            for (rule, key), status in known.items():
                if status == "open" and (rule, key) not in seen:
                    c.execute(text("update issue set status = 'resolved', resolved_on = :d where rule = :r and key = :k"),
                              {"d": today.isoformat(), "r": rule, "k": key})
                    resolved += 1
        return {"new": new, "open": len(seen), "resolved": resolved}

    def read(self, sql: str, params: dict | None = None) -> pd.DataFrame:
        with self.engine.connect() as c:
            return pd.read_sql(text(sql), c, params=params or {})

    def model(self) -> dict[str, pd.DataFrame]:
        names = ["person", "job", "application", "offer", "requisition", "survey_segment", "survey_score"]
        return {n: self.read(f"select * from {n}") for n in names}
