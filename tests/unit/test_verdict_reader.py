"""The release gate of Stage 22 reads this stage's verdict file. Three of that stage's tests, as the gate is here."""

from __future__ import annotations

import hashlib
import json

import pytest

from meridian.stages import s22_gate, s22_inputs
from meridian.stages.s22_pipeline import approve, set_up
from meridian.stages.s22_release import Governance
from meridian.stages.s29_assurance import sign


@pytest.fixture
def g(db):
    out = Governance(db)
    set_up(out)
    return out


def open_checks(g, i):
    return [x["key"] for x in s22_gate.still_open(g.gate(g.store.case(i)))]


def write_export(folder, rows, spoil=False, signed=True):
    folder.mkdir(parents=True)
    rows = [{k: v for k, v in r.items() if k != "signature"} for r in rows]
    text = json.dumps({"records": [{**r, "signature": sign(r) if signed else "0" * 64} for r in rows]})
    (folder / "release_verdicts.json").write_text(text + (" " if spoil else ""), encoding="utf-8")
    (folder / "manifest.json").write_text(json.dumps({
        "stage": 29, "schema_version": "1.0", "scenario_id": "SCN-FY27-BASE", "period": "FY2027", "currency": "USD",
        "files": [{"name": "release_verdicts.json", "sha256": hashlib.sha256(text.encode()).hexdigest()}]}))


def test_release_gate_reads_stage29_verdict_or_fixture(g, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path / "empty"))
    i = approve(g)
    stand_in = s22_inputs.verdicts()
    assert stand_in["simulated_only"] and "SIMULATED ONLY" in str(g.gate(g.store.case(i)))
    rows = [{**r, "verdict": "refused", "reason": "The real check failed"} for r in stand_in["records"]]
    write_export(tmp_path / "exports" / "stage-29", rows)
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    text = str(g.gate(g.store.case(i)))
    assert "SIMULATED ONLY" not in text
    assert open_checks(g, i) == ["assurance"] and "The real check failed" in text


def test_a_broken_stage29_file_blocks_and_is_not_replaced(g, tmp_path, monkeypatch):
    i = approve(g)
    write_export(tmp_path / "exports" / "stage-29", s22_inputs.verdicts()["records"], spoil=True)
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    assert open_checks(g, i) == ["assurance"] and "checksum" in str(g.gate(g.store.case(i)))


def test_a_verdict_with_a_wrong_integrity_code_blocks(g, tmp_path, monkeypatch):
    """The checksum fits, because somebody corrected it too."""
    i = approve(g)
    write_export(tmp_path / "exports" / "stage-29", s22_inputs.verdicts()["records"], signed=False)
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    assert open_checks(g, i) == ["assurance"] and "integrity code" in str(g.gate(g.store.case(i)))
