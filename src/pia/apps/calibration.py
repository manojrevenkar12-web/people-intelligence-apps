"""AI-assisted performance calibration: the assistant reads the evidence, people decide.

Managers rate on different scales: some are lenient, some harsh. Two ways to correct for it:

- ``zscore`` rescales each manager's ratings to the company's spread. It removes leniency, but it also punishes a
  manager whose team is genuinely strong, because it assumes every team has the same mix of performance.
- ``evidence`` reads each review note, turns its concrete statements into an evidence score, and estimates each
  manager's leniency as the gap between their ratings and their own reports' evidence. Ratings move only by that gap,
  and every case where the rating and the evidence disagree by a full point or more goes to the calibration committee
  with the reason. No rating changes without a person seeing why.

The reader here is an offline rule-based extractor; ``reader="claude"`` sends the note to a model with a JSON schema
when ``ANTHROPIC_API_KEY`` is set. The lab measures the offline reader only.
"""
from __future__ import annotations

import json
import os
import re
from collections import defaultdict

import numpy as np

WEIGHTS = [
    (r"\bexpected to have \w+ .* but did not\b", -1), (r"\bnever (missed|slipped on|reopened|struggled with|escalated about|needed help with)\b", 1),
    (r"\b(led|shipped|delivered|owned|cut|automated|launched)\b", 2), (r"\b(mentored|improved|resolved)\b", 1),
    (r"\b(missed|slipped on|struggled with)\b", -2), (r"\b(escalated about|needed help with|reopened)\b", -1),
    (r"\b(attended|participated in|was present at|joined)\b", 0),
]


def read_items(note: str) -> list[int]:
    """Weight of each statement in a note (first matching pattern wins; unknown statements count 0)."""
    out = []
    for item in [x.strip() for x in note.rstrip(".").split(";") if x.strip()]:
        low = item.lower()
        w = next((wt for pat, wt in WEIGHTS if re.search(pat, low)), 0)
        out.append(w)
    return out


def read_items_claude(note: str) -> list[int]:  # pragma: no cover - needs a key and network
    import anthropic
    client = anthropic.Anthropic()
    msg = client.messages.create(model=os.environ.get("PIA_MODEL", "claude-sonnet-4-5"), max_tokens=400, messages=[{"role": "user", "content": (
        "Split this performance note into its statements and weigh each: 2 strong delivery, 1 positive, 0 neutral or attendance, "
        "-1 weak, -2 failure. Negations count as written ('never missed' is positive). Reply with JSON {\"weights\": [..]}.\n\n" + note)}])
    return [int(x) for x in json.loads(msg.content[0].text)["weights"]]


def evidence_score(note: str, reader: str = "offline") -> float:
    items = read_items_claude(note) if reader == "claude" else read_items(note)
    return float(np.mean(items)) if items else 0.0


def calibrate(reviews: list[dict], method: str, flag_gap: float = 1.0, shrink: float = 2.0, reader: str = "offline") -> list[dict]:
    """Returns each review with ``score`` (continuous, for ranking), ``final`` (1-5), ``flagged`` and ``reason``."""
    out = [dict(r) for r in reviews]
    ratings = np.array([r["rating"] for r in out], float)
    if method == "raw":
        for r in out:
            r.update(score=float(r["rating"]), final=r["rating"], flagged=False, reason="")
        return out
    by_mgr = defaultdict(list)
    for i, r in enumerate(out):
        by_mgr[r["manager"]].append(i)
    if method == "zscore":
        mu, sd = ratings.mean(), ratings.std() or 1.0
        for idx in by_mgr.values():
            v = ratings[idx]
            if len(idx) >= 3:
                z = (v - v.mean()) / (v.std() or 1.0)
                adj = mu + z * sd
            else:
                adj = v
            for i, a in zip(idx, adj, strict=True):
                out[i].update(score=float(a), final=int(np.clip(np.rint(a), 1, 5)), flagged=False, reason="rescaled to the company spread")
        return out
    ev = np.array([evidence_score(r["note"], reader) for r in out])
    slope, icept = np.polyfit(ev, ratings, 1)                 # what rating the evidence implies, company-wide
    implied = icept + slope * ev
    for idx in by_mgr.values():
        gap = ratings[idx] - implied[idx]
        lean = gap.sum() / (len(idx) + shrink)                 # shrunk: one review cannot make a manager lenient
        for i in idx:
            adj = ratings[i] - lean
            flagged = abs(ratings[i] - implied[i]) >= flag_gap
            reason = (f"manager rates {lean:+.1f} against the evidence across {len(idx)} reports" if abs(lean) >= 0.25 else "")
            if flagged:
                reason = (reason + "; " if reason else "") + f"rating {ratings[i]:.0f} vs evidence {implied[i]:.1f}: committee review"
            out[i].update(score=float(adj), final=int(np.clip(np.rint(adj), 1, 5)), flagged=bool(flagged), reason=reason, evidence=float(ev[i]))
    return out


def quality(cal: list[dict], top_share: float) -> dict:
    """How well the calibrated ratings track true performance (known only in the simulation)."""
    from scipy.stats import spearmanr
    true = np.array([r["true_perf"] for r in cal])
    score = np.array([r["score"] for r in cal]) + np.random.default_rng(0).normal(0, 1e-6, len(cal))   # break ties fairly
    k = max(1, int(round(top_share * len(cal))))
    top_true = set(np.argsort(-true)[:k])
    top_score = set(np.argsort(-score)[:k])
    return {"spearman": float(spearmanr(score, true).statistic), "promotion_precision": len(top_true & top_score) / k,
            "flagged": int(sum(r.get("flagged", False) for r in cal)), "changed": int(sum(r["final"] != r["rating"] for r in cal)), "reviews": len(cal)}


def reader_accuracy(reviews: list[dict]) -> float:
    """Share of statements the offline reader weighs exactly as the truth does."""
    ok = tot = 0
    for r in reviews:
        got = read_items(r["note"])
        for a, b in zip(got, r["labels"], strict=False):
            ok += a == b
            tot += 1
    return ok / tot if tot else 0.0
