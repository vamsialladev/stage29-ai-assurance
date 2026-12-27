"""Prices, costs and labels of the real model run, word for word from the runner. The part that calls a model is not here."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
CAPS = {3: 6_000_000}  # in millionths of a dollar
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-6": (2.00, 10.00),
}  # dollars per million tokens, in and out
PRICES_READ = "2026-12-26"
MODELS = tuple(PRICES)  # the default model first, so a cap never cuts it short
WORKERS = 4
LABEL = "measured (real model run on synthetic data)"


class Stop(RuntimeError):
    """The run may not start, or may not go on. Nothing more is sent."""


def digest(x: Any) -> str:
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def cost(model: str, tokens_in: int, tokens_out: int) -> int:
    p = PRICES[model]  # dollars per million tokens are millionths of a dollar per token
    return math.ceil(round(tokens_in * p[0] + tokens_out * p[1], 6))


def said(r: Any) -> dict[str, Any] | None:
    """The JSON of a finished answer. A refusal, a cut-off answer or broken JSON is no answer, and counts as wrong."""
    if r is None or r.stop_reason != "end_turn":
        return None
    text = next((b.text for b in reversed(r.content) if b.type == "text"), "")
    try:
        out = json.loads(text)
    except ValueError:
        return None
    return out if isinstance(out, dict) else None


def percentile(xs: list[int], q: float) -> int | None:
    return sorted(xs)[max(0, math.ceil(q * len(xs)) - 1)] if xs else None


def usage(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Money, tokens and speed of one model in one run. Lost calls are in the cost and not in the speed."""
    calls = [c for r in rows for c in r["calls"]]
    good = [c for c in calls if c["tokens_in"] is not None]
    spent, cases = sum(c["cost_microusd"] for c in calls), len(rows)
    return {
        "cases_sent": cases,
        "calls": len(calls),
        "calls_lost": len(calls) - len(good),
        "refused": sum(c["stop"] == "refusal" for c in calls),
        "cut_off": sum(c["stop"] == "max_tokens" for c in calls),
        "tokens_in": sum(c["tokens_in"] for c in good),
        "tokens_out": sum(c["tokens_out"] for c in good),
        "cost_microusd": spent,
        "cost_usd": round(spent / 1e6, 6),
        "usd_per_1000_cases": round(spent / cases / 1000, 4) if cases else None,
        "p50_ms": percentile([c["latency_ms"] for c in good], 0.5),
        "p95_ms": percentile([c["latency_ms"] for c in good], 0.95),
        "calls_at_once": WORKERS,
    }
