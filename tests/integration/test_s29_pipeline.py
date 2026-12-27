"""The whole Stage 29 run, its scenarios, its API, its snapshot and its documents."""

from __future__ import annotations

import http.client
import json
import shutil
import threading

import pytest
from helpers import copy_db

from meridian.core import exports
from meridian.stages import s22_inputs, s22_pipeline, s29_pipeline, s29_scenarios
from meridian.stages import s29_data as data
from meridian.stages.s29_config import DISCLOSURE
from meridian.web import server, snapshot

API = "/api/v1/stage29"
ENG, RISK, AUDIT, OPS, COMM = "u-group-eng", "u-group-risk", "u-group-audit", "u-group-ops", "u-group-comm"


def test_the_story_from_a_spoiled_set_to_two_verdicts(demo29_run):
    r = demo29_run[0]
    s, b = r["first"]["spoiled_set"], r["second"]
    assert len(s["found"]) == s["replaced"] == 7 and s["report_unchanged"] and s["faults_in_the_new_set"] == 0
    assert s["status"] == "invalidated" and "No rule is frozen" in s["without_a_rule"]
    assert [(v["version"], v["verdict"]) for v in r["verdicts"]] == [("1.1.0", "allowed"), ("1.2.0", "refused")]
    assert "cannot authorize" in b["own_authorization"] and "8 of 10" in b["against_the_rule"]
    assert "do not hold" in b["after_the_permission_was_taken"] and b["appeal"]["answer"]
    assert r["problems"] == [] and r["cases_needed"] == 73


def test_scenarios_and_their_total(demo29_run):
    s = demo29_run[0]["scenarios"]
    assert (s["passed"], s["total"]) == (3, 3), [r["differences"] for r in s["results"]]


def test_the_verdicts_come_before_stage22s_release(demo29_run):
    """Each stage keeps its own simulated clock. The dates still have to make sense together."""
    with open(demo29_run[1] / "reports" / "stage-22" / "reviewer_log.csv", encoding="utf-8") as f:
        first_review = f.readlines()[1].split(",")[-2]
    assert all(v["issued_at"] < first_review for v in demo29_run[0]["verdicts"])


def test_an_unresolved_failure_keeps_stage22s_release_blocked(demo29_run):
    """The exit test: Stage 22's real gate reads the file as it was written."""
    folder = demo29_run[1] / "exports" / "stage-29"
    d = s29_scenarios.gate_drill(folder)
    assert d == demo29_run[0]["gate"]
    real, changed = d["with_the_real_file"], d["after_one_changed_figure"]
    assert (real["approving_1.1.0"], real["releasing_1.1.0"]) == ("allowed", "allowed")
    assert real["open_for_1.2.0"] == ["assurance"] and real["approving_1.2.0"] == "Blocked"
    assert (changed["approving_1.1.0"], changed["releasing_1.1.0"]) == ("Blocked", "InvalidState")
    assert "checksum" in changed["says"]["1.2.0"]


def test_both_stages_reach_the_same_files_again(demo29_run, tmp_path, monkeypatch):
    """Stage 22 reads Stage 29's file, and Stage 29 reads Stage 22's. A second round must not change either."""
    shutil.copytree(demo29_run[1] / "exports", tmp_path / "exports")
    shutil.copytree(demo29_run[1] / "reports", tmp_path / "reports")
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    def files():
        return {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob("*.json")
                if "stage-22" in str(p) or "stage-29" in str(p)}
    seen = []
    for n in (1, 2):  # the first round still read the verdicts of an older revision
        s22_pipeline.demo(tmp_path / f"{n}.db")
        s29_pipeline.demo(tmp_path / f"{n}.db")
        seen.append(files())
    assert [k for k, v in seen[0].items() if seen[1][k] != v] == [] and len(seen[0]) > 15


def test_on_an_empty_folder_stage22_uses_the_stand_in(demo28_run, tmp_path, monkeypatch):
    shutil.copytree(demo28_run[1], tmp_path, dirs_exist_ok=True)
    shutil.rmtree(tmp_path / "exports" / "stage-29", ignore_errors=True)
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    r = s22_pipeline.demo(copy_db(demo28_run[2], tmp_path / "x.db"))
    assert r["verdict_source"]["simulated_only"]
    assert r["manifest"]["fixture_inputs"] == [{"file": s22_inputs.STAND_IN, "replace_with_stage": 29}]
    # A reader is told about the stand-in, and has to say that it can live with that.
    assert exports.read(22)["problems"] == ["Stage 22: it was built on stand-in data"]
    second = s29_pipeline.demo(tmp_path / "x.db")
    assert [v["verdict"] for v in second["verdicts"]] == ["allowed", "refused"] and second["problems"] == []


def test_no_candidate_file_means_no_run(demo29_run, tmp_path, monkeypatch):
    shutil.copytree(demo29_run[1] / "exports", tmp_path / "exports")
    (tmp_path / "exports" / "stage-22" / "release_candidates.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("MERIDIAN_OUT", str(tmp_path))
    with pytest.raises(RuntimeError, match="no candidate to judge"):
        s29_pipeline.fresh(tmp_path / "x.db")


def test_a_second_run_on_the_same_database_is_refused(demo29_run, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(demo29_run[1]))
    db = copy_db(demo29_run[2], tmp_path / "x.db")
    for again in (s29_pipeline.demo, s29_pipeline.fresh):
        with pytest.raises(RuntimeError, match="already run"):
            again(db)


def test_pages_documents_and_reports_disclose_the_single_author(demo29_run, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(demo29_run[1]))
    from meridian.stages import s29_docs
    files = snapshot.build_29(demo29_run[2])
    pages = [t for n, t in files.items() if n.endswith(".html")]
    assert len(pages) == 8 and all("It is not independent assurance." in t for t in pages)
    assert all(DISCLOSURE in t for t in s29_docs.build().values())
    for name in ("release_verdicts", "quality_constraints", "scorecards", "decisions"):
        body = json.loads(files[f"data/{name}.json"])
        assert all(r["disclosure"] == DISCLOSURE for r in body["records"])
    for f in (demo29_run[1] / "reports" / "stage-29").glob("*.json"):
        assert DISCLOSURE in f.read_text(encoding="utf-8"), f.name


def test_snapshot_is_clean_and_read_only(demo29_run, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(demo29_run[1]))
    files = snapshot.build_29(demo29_run[2])
    assert snapshot.scan(files) == [] and "/assurance/appeal" not in "".join(files.values())
    assert "98 of 100" in files["index.html"] and "8 of 10" in files["index.html"] and "$0.24" in files["index.html"]


def test_the_documents_match_the_results(demo29_run, monkeypatch):
    from meridian.stages import s29_docs
    monkeypatch.setenv("MERIDIAN_OUT", str(demo29_run[1]))
    for name, text in s29_docs.build().items():
        assert (s29_docs.FOLDER / name).read_text(encoding="utf-8") == text, f"run the docs command: {name}"


@pytest.fixture
def ask(demo29_run, demo22_run, tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_OUT", str(demo29_run[1]))
    db = copy_db(demo22_run[2], tmp_path / "api.db")
    s29_pipeline.fresh(db)
    srv = server.make_server(db)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def go(method, path, user, body=None):
        c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=20)
        headers = {"X-Meridian-User": user, **({"Content-Type": "application/json"} if body is not None else {})}
        c.request(method, API + path, json.dumps(body) if body is not None else None, headers)
        r = c.getresponse()
        out = (r.status, json.loads(r.read()))
        c.close()
        return out
    yield go
    srv.shutdown()
    srv.server_close()
    app = srv.RequestHandlerClass.app
    app.desk.provider.close()
    app.db.close()


def test_the_api_follows_the_rules(ask):
    run = {"action_key": "a:1", "case_id": "CASE-290002", "set_id": data.FIRST}
    assert ask("POST", "/runs", ENG, run)[0] == 409  # no frozen rule
    assert ask("POST", "/rules/freeze", ENG, {})[0] == 403 and ask("POST", "/rules/freeze", RISK, {})[0] == 201
    assert ask("POST", "/runs", "u-analyst-1", run)[0] == 403 and ask("POST", "/runs", "nobody", run)[0] == 401
    assert ask("POST", "/sets/check", AUDIT, {"set_id": data.FIRST})[1]["found"] == 7
    assert ask("POST", "/runs", ENG, run)[0] == 409  # a spoiled set
    assert ask("POST", "/sets/rebuild", AUDIT, {})[1]["replaced"] == 7
    assert ask("POST", "/sets/check", AUDIT, {"set_id": data.SECOND})[1]["found"] == 0
    run["set_id"] = data.SECOND
    status, made = ask("POST", "/runs", ENG, run)
    assert status == 201 and ask("POST", "/runs", ENG, run)[0] == 200
    assert ask("GET", f"/runs/{made['run_id']}", RISK)[1]["body"]["score"]["critical"]["passed"] == 8
    say = {"action_key": "a:2", "case_id": "CASE-290002", "outcome": "allow", "reason": "It costs 40% less"}
    assert ask("POST", "/recommendations", ENG, say)[0] == 201
    yes = {"action_key": "a:3", "case_id": "CASE-290002", "outcome": "allowed", "reason": "It costs 40% less"}
    assert ask("POST", "/verdicts", ENG, yes)[0] == 403
    status, answer = ask("POST", "/verdicts", RISK, yes)
    assert status == 409 and "8 of 10" in answer["error"]["message"]
    assert ask("POST", "/verdicts", RISK, {**yes, "action_key": "a:4", "outcome": "refused"})[1]["state"] == "refused"
    ask_again = {"action_key": "a:5", "case_id": "CASE-290002", "lang": "es", "text": "Revisen esto otra vez"}
    assert ask("POST", "/escalations", OPS, ask_again)[0] == 201
    about = ask("GET", "/cases/CASE-290002", COMM)[1]["appeals"][0]["event_id"]
    reply = {"action_key": "a:6", "case_id": "CASE-290002", "about": about, "message": "It stays refused"}
    assert ask("POST", "/appeals/answer", ENG, reply)[0] == 403
    assert ask("POST", "/appeals/answer", COMM, reply)[0] == 201


def test_permissions_and_labels_over_the_api(ask):
    take = {"user_id": RISK, "permission": "freeze_rule", "change": "revoke", "reason": "Moves to another team"}
    assert ask("POST", "/permissions", ENG, take)[0] == 403 and ask("POST", "/permissions", COMM, take)[0] == 201
    assert ask("POST", "/rules/freeze", RISK, {})[0] == 403
    assert ask("POST", "/permissions", COMM, {**take, "change": "grant"})[0] == 201
    assert ask("POST", "/rules/freeze", RISK, {})[0] == 201
    rule = {"item_id": "TSK-290015", "reason": "Eight days is too early"}
    assert ask("POST", "/adjudications", RISK, rule)[0] == 403 and ask("POST", "/adjudications", AUDIT, rule)[0] == 201


def test_invalid_input_and_failed_dependency(ask):
    good = {"action_key": "a:1", "case_id": "CASE-290001", "set_id": data.FIRST}
    for bad in ({k: v for k, v in good.items() if k != "set_id"}, {**good, "extra": "x"}, {**good, "set_id": 7}):
        assert ask("POST", "/runs", ENG, bad)[0] == 400, bad
    assert ask("POST", "/sets/check", AUDIT, {"set_id": data.DEV})[0] == 400
    assert ask("POST", "/sets/check", AUDIT, {"set_id": "sealed-set-9.0"})[0] == 404
    assert ask("POST", "/permissions", COMM, {"user_id": ENG, "permission": "run", "change": "maybe",
                                              "reason": "Not sure yet"})[0] == 400
    assert ask("GET", "/cases/CASE-999999", RISK)[0] == 404 and ask("GET", "/runs/none", RISK)[0] == 404
    assert ask("GET", "/nothing", RISK)[0] == 404 and ask("POST", "/nothing", RISK, {})[0] == 404
    assert ask("GET", "/cases", "u-reviewer-1")[0] == 403 and ask("GET", "/export", OPS)[0] == 200
    assert len(ask("GET", "/permissions", AUDIT)[1]["permissions"]) == 4
