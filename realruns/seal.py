"""The cases of each run are written once and sealed with a fingerprint, together with the prompt and the scoring code."""

from __future__ import annotations

import hashlib
import json
from importlib import import_module
from typing import Any

from realruns.core import CAPS, HERE, Stop, digest

FOLDER = HERE / "cases"
SEALED = FOLDER / "SEALED.json"


def spec(number: int) -> Any:
    if number not in CAPS:
        raise Stop(f"there is no run {number}")
    return import_module(f"realruns.run{number}")


def _code(number: int) -> str:
    return hashlib.sha256((HERE / f"run{number}.py").read_text(encoding="utf-8").encode()).hexdigest()


def fingerprint(number: int, cases: list[dict[str, Any]]) -> dict[str, Any]:
    return {"cases": len(cases), "cases_sha256": digest(cases), "prompt_and_scoring_sha256": _code(number)}


def load(number: int) -> list[dict[str, Any]]:
    """The sealed cases. A changed case, prompt or scoring rule stops the run."""
    try:
        cases = json.loads((FOLDER / f"run-{number}.json").read_text(encoding="utf-8"))["cases"]
        sealed = json.loads(SEALED.read_text(encoding="utf-8"))[str(number)]
    except (OSError, ValueError, KeyError):
        raise Stop(f"the cases of run {number} are not sealed yet") from None
    if fingerprint(number, cases) != sealed:
        raise Stop(f"the cases, the prompt or the scoring of run {number} changed after they were sealed")
    return cases
