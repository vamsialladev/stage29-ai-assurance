"""What Stages 22, 27 and 30 may rely on. Each consumer reads only the fields it needs."""

from __future__ import annotations

import json

import pytest
from jsonschema import Draft202012Validator

from meridian import paths
from meridian.core import exports
from meridian.stages import s22_inputs, s29_export
from meridian.stages.s22_config import check_claims
from meridian.stages.s29_assurance import is_signed


def load(run, name):
    return json.loads((run[1] / "exports" / "stage-29" / f"{name}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", (*s29_export.RECORDS, "manifest"))
def test_stage29_export_schema(demo29_run, name):
    file = paths.CONTRACTS / f"stage-29-{name.replace('_', '-')}.schema.json"
    schema = json.loads(file.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    errors = [f"{list(e.path)}: {e.message}" for e in Draft202012Validator(schema).iter_errors(load(demo29_run, name))]
    assert not errors, errors[:3]
    check_claims(json.dumps(load(demo29_run, name)))


def test_the_export_reads_back_with_every_checksum(demo29_run):
    got = exports.read(29, folder=demo29_run[1] / "exports" / "stage-29")
    assert got["problems"] == [] and set(got["records"]) == set(s29_export.RECORDS)
    m = load(demo29_run, "manifest")
    assert [i["stage"] for i in m["inputs"]] == [22, 23, 24, 28] and m["fixture_inputs"] == []
    assert all(i["status"] == "real local export" for i in m["inputs"])


def test_stage22_finds_one_signed_verdict_for_each_build(demo29_run):
    v = s22_inputs.verdicts(demo29_run[1] / "exports" / "stage-29")
    assert v["problems"] == [] and not v["simulated_only"]
    built = json.loads((demo29_run[1] / "exports" / "stage-22" / "release_candidates.json").read_text(encoding="utf-8"))
    assert {(r["subject"], r["version"], r["artifact_hash"]) for r in v["records"]} == {
        (r["subject"], r["version"], r["artifact_hash"]) for r in built["records"]}
    assert all(is_signed(r) for r in v["records"])


def test_quality_constraints_export_for_stage27(demo29_run):
    q = load(demo29_run, "quality_constraints")["records"][0]
    assert q["floors_bp"] == {"overall": 9500, "critical": 9500} and q["critical_from_minor"] == 200000
    assert q["allowed_versions"] == ["1.1.0"] and q["refused_versions"] == ["1.2.0"]


def test_stage30_sees_the_invalid_run_and_every_disclosure(demo29_run):
    cards = load(demo29_run, "scorecards")["records"]
    assert [(c["version"], c["status"]) for c in cards] == [("1.1.0", "invalidated"), ("1.1.0", "current"),
                                                          ("1.2.0", "current")]
    assert all(c["label"] == "synthetic · unverified (assumption)" and c["latency_ms"] is None for c in cards)
    have = {e["evidence_id"] for e in load(demo29_run, "evidence")["records"]}
    ds = load(demo29_run, "decisions")["records"]
    assert len(ds) == 3 and all(set(d["evidence_ids"]) <= have and d["dissent"] and d["disclosure"] for d in ds)
    assert all("Approved by Vamsi on 2026-12-27" in d["approval_status"] for d in ds)
