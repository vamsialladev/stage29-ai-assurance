"""The real model run: its figures come from the saved answers, and nothing here can call a model."""

from __future__ import annotations

import json
import re

import pytest

from meridian import paths
from realruns import __main__ as run
from realruns import core, seal

SUMMARY = json.loads((paths.ROOT / "reports/real-runs/summary.json").read_text(encoding="utf-8"))
SAVED = json.loads(run.REPORT.read_text(encoding="utf-8"))
STAGE = SUMMARY["stages"]["29"]
NOTE = (paths.ROOT / "docs/stages/29/REAL_MODEL_RUN.md").read_text(encoding="utf-8")


def test_the_saved_answers_give_the_saved_report():
    assert run.again()


def test_the_cases_the_prompt_and_the_scoring_are_the_sealed_ones(monkeypatch, tmp_path):
    cases = seal.load(run.NUMBER)
    assert len(cases) == SAVED["sealed"]["cases"] and seal.fingerprint(run.NUMBER, cases) == SAVED["sealed"]
    (tmp_path / f"run-{run.NUMBER}.json").write_text(json.dumps({"cases": cases[:-1]}), encoding="utf-8")
    monkeypatch.setattr(seal, "FOLDER", tmp_path)
    with pytest.raises(core.Stop, match="changed after they were sealed"):
        seal.load(run.NUMBER)


def test_every_case_has_an_answer_and_the_money_adds_up():
    for model, m in SAVED["models"].items():
        assert m["complete"] and m["answered"] == m["of"]
        paid = SUMMARY["runs"][str(run.NUMBER)]["usage"][model]
        price = paid["usd_per_million_tokens"]
        from_tokens = paid["tokens_in"] * price["in"] + paid["tokens_out"] * price["out"]
        assert abs(from_tokens - paid["cost_microusd"]) <= paid["calls_answered"]
        assert paid["cost_microusd"] + paid["reserved_for_lost_microusd"] == m["usage"]["cost_microusd"]
        assert paid["calls_lost"] == m["usage"]["calls_lost"]


def test_the_note_the_summary_and_the_report_agree():
    said = [STAGE[k] for k in ("short", "finding", "before", "after", "limits")]
    for text in (SUMMARY["label"], SUMMARY["status"], *said):
        assert text in NOTE, text[:60]
    for row in STAGE["table"]:
        assert f"| {' | '.join(row)} |" in NOTE
    shown = {x[0]: x[1:] for x in STAGE["table"]}
    use = [m["usage"] for m in SAVED["models"].values()]
    assert shown["Time for one call, p50 and p95"] == [
        f"{u['p50_ms'] / 1000:.2f} s and {u['p95_ms'] / 1000:.2f} s" for u in use]
    counts = set(re.findall(r"\d+ of \d+", json.dumps(STAGE["table"])))
    known = set()

    def walk(x):
        if isinstance(x, dict):
            if "passed" in x and "cases" in x:
                known.add(f"{x['passed']} of {x['cases']}")
            for v in x.values():
                walk(v)
    walk(SAVED["models"])
    assert counts and counts <= known


def test_the_note_is_on_the_first_page_of_the_app(demo29_run, monkeypatch):
    from meridian.web import snapshot
    monkeypatch.setenv("MERIDIAN_OUT", str(demo29_run[1]))
    pages = snapshot.build_29(demo29_run[2])
    assert "Drafted by an AI assistant and approved by Vamsi on 2026-12-27" in pages["index.html"]
    assert sum("same question with real models" in x for x in pages.values()) == 1


def test_no_code_here_can_call_a_model():
    for folder in ("meridian", "realruns", "explorer"):
        for p in (paths.ROOT / folder).rglob("*.py"):
            code = p.read_text(encoding="utf-8")
            assert not re.search(r"import anthropic|from anthropic|ANTHROPIC_API_KEY|api_key", code), p.name
