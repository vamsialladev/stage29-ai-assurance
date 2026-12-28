"""A note on the first page of a stage whose question was asked again with real models. The app calls no model."""

from __future__ import annotations

import json
from functools import lru_cache
from html import escape
from typing import Any

from meridian import paths

STAGES = {"AssuranceSite": "29"}


@lru_cache
def summary() -> dict[str, Any] | None:
    """The committed summary, always from the repository: a demo in another folder does not repeat a paid run."""
    try:
        return json.loads((paths.ROOT / "reports" / "real-runs" / "summary.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def note(site: str) -> str:
    stage, s = STAGES.get(site), summary()
    x = (s or {}).get("stages", {}).get(stage)
    if x is None:
        return ""
    return ('<section class="panel"><h2>Later: the same question with real models</h2>'
            f'<p>{escape(x["short"], quote=False)}</p>'
            f'<p><strong>What changes:</strong> {escape(x["after"], quote=False)}</p>'
            f'<p class="label">{escape(s["label"])}, {s["days"][0]}. Drafted by an AI assistant and approved by '
            "Vamsi on 2026-12-27. The "
            "figures on this page are from before that run, and this app still calls no model. Details: "
            f"docs/stages/{stage}/REAL_MODEL_RUN.md</p></section>")
