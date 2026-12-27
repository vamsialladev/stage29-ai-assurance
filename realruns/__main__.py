"""Score the saved answers of real model run 3 again, and compare the result with the saved report.

python -m realruns

It calls no model, needs no key and writes nothing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from realruns import seal
from realruns.core import CAPS, HERE, LABEL, MODELS, PRICES, PRICES_READ, Stop, usage

NUMBER = 3
ANSWERS, REPORT = HERE / "answers" / f"run-{NUMBER}.jsonl", HERE.parent / "reports" / "real-runs" / f"run-{NUMBER}.json"


def report(number: int, answers: Path, label: str) -> dict[str, Any]:
    spec, rows = seal.spec(number), [json.loads(x) for x in answers.read_text(encoding="utf-8").splitlines()]
    if {r["label"] for r in rows} != {label}:
        raise Stop("these answers have another label")
    cases = spec.cases()
    sent = sum(c.get("rounds", 1) for c in cases)
    base = spec.baselines(cases) if hasattr(spec, "baselines") else None
    models = {}
    for m in MODELS:
        mine = [r for r in rows if r["model"] == m]
        best = {
            (r["case_id"], r["round"]): r["answer"] for r in mine
        }  # a case that was lost and tried again counts once, with its last answer
        if mine:
            u = usage(mine)
            models[m] = {
                "complete": len(best) == sent,
                "answered": len(best),
                "of": sent,
                "usage": u,
                "result": spec.report(cases, best),
            }
            if number == 4:
                models[m]["economics"] = spec.economics(
                    base["today's matcher"], models[m]["result"], u["cost_microusd"] / u["cases_sent"]
                )
    return {
        "run": number,
        "title": spec.title,
        "stages": list(spec.stages),
        "label": label,
        "sealed": json.loads(seal.SEALED.read_text(encoding="utf-8"))[str(number)],
        "prices": {
            "read_on": PRICES_READ,
            "usd_per_million_tokens": {m: {"in": p[0], "out": p[1]} for m, p in PRICES.items()},
        },
        "cap_usd": CAPS[number] / 1e6,
        "cost_microusd": sum(m["usage"]["cost_microusd"] for m in models.values()),
        "effort": "low",
        "models": models,
        "baselines": base,
        "days": sorted({r["at"][:10] for r in rows}),
        "limits": "One author made the cases, the prompt and the answer key, and everything is synthetic. A model that refuses or does not finish an answer gets no credit for it. "
        "Speed was measured from one home connection with up to four calls at once.",
    }


def again() -> bool:
    """True if scoring the saved answers again gives the saved report."""
    return json.loads(json.dumps(report(NUMBER, ANSWERS, LABEL))) == json.loads(REPORT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    same = again()
    print(f"Run {NUMBER}, scored again: {'the same as' if same else 'DIFFERENT from'} reports/real-runs/run-{NUMBER}.json")
    raise SystemExit(0 if same else 1)
