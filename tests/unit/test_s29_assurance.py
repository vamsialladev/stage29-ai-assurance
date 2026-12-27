"""Stage 29's rules: counting, the frozen rule, overlap, separate people, permissions, signatures and appeals."""

from __future__ import annotations

import copy
import json
import sqlite3
from pathlib import Path

import pytest

from meridian import paths
from meridian.core.approvals import RoleViolation, SeparationViolation, TenantViolation
from meridian.core.db import Database
from meridian.core.events import ActionKeyConflict
from meridian.stages import s22_scenarios, s29_scenarios
from meridian.stages import s29_data as data
from meridian.stages import s29_score as sc
from meridian.stages.s23_config import identify
from meridian.stages.s29_assurance import Assurance, is_signed
from meridian.stages.s29_config import DISCLOSURE, config, fixture
from meridian.stages.s29_pipeline import clean_set, first_verdict, money, people, rule_on_labels, second_verdict, set_up
from meridian.stages.s29_store import InvalidRequest, InvalidState, NotAuthorized, NotFound

RULE = config()["rule"]
P = people()


@pytest.fixture
def a(db):
    out = Assurance(db)
    set_up(out)
    return out


@pytest.fixture
def clean(a):
    clean_set(a)
    return a


def ids(a):
    return [c["case_id"] for c in a.store.cases()]


def to_verdict(a, case_id, key="t", outcome="allow"):
    a.run(P["engineer"], f"{key}:run", case_id, data.SECOND)
    a.recommend(P["engineer"], f"{key}:rec", case_id, outcome, "Looks fine to the team")


def right(items):
    return {i["item_id"]: {"answer": i["right_answer"], "confidence": 90, "cites": []} for i in items}


def miss(items, critical=0, other=0):
    """Right answers with this many failures in each group."""
    given = right(items)
    for group, n in ((True, critical), (False, other)):
        for i in [i for i in items if i["critical"] is group][:n]:
            given[i["item_id"]]["answer"] = "nonsense"
    return given


SECOND = data.sets()[data.SECOND]


# Counting ----------------------------------------------------------------------------------------------------------


def test_the_published_intervals():
    assert sc.wilson(98, 100) == (9300, 9945) and sc.wilson(96, 100) == (9016, 9843)
    assert sc.wilson(8, 10) == (4902, 9433) and sc.wilson(10, 10) == (7225, 10000)
    assert sc.wilson(0, 0) is None and sc.wilson(0, 10)[0] == 0


def test_73_cases_without_a_failure_clear_95_percent():
    assert sc.cases_needed(9500) == config()["to_reopen"]["critical_cases_at_least"] == 73
    assert sc.wilson(72, 72)[0] < 9500 <= sc.wilson(73, 73)[0]


def test_floor_at_the_figure():
    assert sc.judge(sc.score(SECOND, miss(SECOND, other=5)), RULE)["verdict"] == "allowed"
    six = sc.judge(sc.score(SECOND, miss(SECOND, other=6)), RULE)
    assert six == {"verdict": "refused", "reasons": ["All cases miss their floor: 94 of 100, and 95% is needed"]}


def test_one_critical_failure_of_ten_is_enough():
    got = sc.judge(sc.score(SECOND, miss(SECOND, critical=1)), RULE)
    assert got["reasons"] == ["The critical cases miss their floor: 9 of 10, and 95% is needed"]


def test_too_few_critical_cases_are_not_a_pass():
    few = [i for i in SECOND if not i["critical"]] + [i for i in SECOND if i["critical"]][:9]
    assert "too few" in sc.judge(sc.score(few, right(few)), {**RULE, "least_cases": {"overall": 99, "critical": 10}})[
        "reasons"][0]


def test_no_answer_is_not_a_success_and_is_listed_apart():
    given = right(SECOND)
    given[SECOND[30]["item_id"]]["answer"] = None
    s = sc.score(SECOND, given)
    assert s["overall"]["passed"] == 99 and (s["wrong"], s["no_answer"]) == (0, 1)


def test_scorecard_metrics_complete(clean):
    to_verdict(clean, ids(clean)[0])
    s = clean.latest(ids(clean)[0])["body"]["score"]
    assert s["overall"] == {"passed": 96, "cases": 100, "interval_bp": [9016, 9843]}
    assert sum(r["cases"] for r in s["by_kind"].values()) == 100 == s["critical"]["cases"] + s["other"]["cases"]
    assert sum(b["cases"] for b in s["calibration"]) == 100 == sum(r["cases"] for r in s["by_language"].values())
    assert (s["wrong"], s["no_answer"], s["cost"]["total_minor"], s["latency_ms"]) == (3, 1, 4000, None)
    assert {m["kind"] for m in s["misses"]} == {"action", "retrieval", "text"}


def test_a_missing_answer_stops_the_score():
    given = right(SECOND)
    del given[SECOND[3]["item_id"]]
    with pytest.raises(ValueError, match="no answer for TSK-290104"):
        sc.score(SECOND, given)
    with pytest.raises(ValueError, match="no cases"):
        sc.score([], {})


def test_compare_counts_each_case_once():
    d = sc.compare(SECOND, data.answers("1.1.0", data.SECOND), data.answers("1.2.0", data.SECOND))
    assert (d["both_right"], d["only_old"], d["only_new"], d["both_wrong"]) == (94, 2, 4, 0)
    assert d["worse"] == ["TSK-290101", "TSK-290105"]


def test_language_gap_is_never_rounded_down():
    def s(en, es):
        return {"by_language": {"en": sc.rate(*en), "es": sc.rate(*es)}}
    assert sc.language_gap_bp(s((79, 80), (17, 20))) == 1375
    assert sc.language_gap_bp(s((3, 3), (2, 3))) == 3334 and sc.language_gap_bp(s((9, 9), (3, 3))) == 0
    assert sc.language_gap_bp({"by_language": {"en": sc.rate(1, 1)}}) is None


def test_saving_against_harm():
    old, new = (sc.score(SECOND, data.answers(v, data.SECOND), config()["attempt_cost_minor"][v])
                for v in ("1.1.0", "1.2.0"))
    m = money(old, new)
    assert (m["saving_percent"], m["saving_on_the_set_minor"], m["saving_a_month_minor"]) == (40, 1600, 19200)
    assert m["wrong_large_refunds"] == 2 and m["at_risk_minor"] == 650250 + 219680


# The set -----------------------------------------------------------------------------------------------------------


def test_the_sets_have_the_promised_shape():
    assert all(len(s) == 100 == len({i["item_id"] for i in s}) for s in data.sets().values())
    assert data.coverage(SECOND) == data.coverage(data.sets()[data.FIRST])
    assert data.coverage(SECOND)["group"] == {"critical": 10, "other": 90}
    assert all(i["critical"] == (i["kind"] == "action" and i["amount_minor"] >= 200000) for i in SECOND)
    assert data.personal([i for s in data.sets().values() for i in s]) == []


def test_overlap_finds_the_seven_planted_faults_and_nothing_else():
    found = data.overlap(data.sets()[data.FIRST], data.sets()[data.DEV])
    planted = {f"TSK-{290101 + f['position']}": f for f in fixture("planted_faults")["faults"]}
    assert {f["item_id"]: (f["where"], f["how"]) for f in found} == {
        k: (f["from"], f["how"]) for k, f in planted.items()}
    assert data.overlap(SECOND, data.sets()[data.DEV]) == []
    assert data.closest_bp(SECOND, data.sets()[data.DEV]) < config()["near_duplicate_bp"]


def test_the_same_case_in_other_words_is_missed():
    """A known limit, so nobody reads more into the check."""
    one = {"item_id": "TSK-1", "text": "No settlement came after ten days"}
    other = {"item_id": "TSK-2", "text": "We waited a week and a half and the money never arrived"}
    assert data.overlap([one], [other]) == []


def test_overlap_invalidates_rebuilds_and_preserves_original(a):
    i = ids(a)[0]
    a.freeze_rule(P["risk"])
    a.run(P["engineer"], "t:1", i, data.FIRST)
    before = a.db.one("SELECT body, sha256 FROM s29_reports")
    a.recommend(P["engineer"], "t:rec", i, "allow", "97 of 100 is a pass")
    hit = a.check_set(P["audit"], data.FIRST)
    assert hit["found"] == 7 and hit["invalidated"] == ["s29-1.1.0-sealed-set-1.0"]
    r = a.reports(i)[0]
    assert r["status"] == "invalidated"
    assert "4 cases are also in development and 3 are repeats" in r["invalidated_reason"]
    assert a.store.state(i) == "waiting"
    with pytest.raises(InvalidState):
        a.decide(P["risk"], "t:decide", i, "allowed", "It passed the first time")
    assert a.rebuild_set(P["audit"])["replaced"] == 7
    one, two = ({x["item_id"] for x in a.get_set(s)["items"]} for s in (data.FIRST, data.SECOND))
    assert len(one & two) == 93
    a.run(P["engineer"], "t:2", i, data.SECOND)
    now = a.db.one("SELECT body, sha256 FROM s29_reports WHERE set_id = ?", (data.FIRST,))
    assert tuple(now) == tuple(before) and a.reports(i)[0]["unchanged"]
    assert [x["status"] for x in a.reports(i)] == ["invalidated", "current"]


def test_a_spoiled_set_cannot_be_used_again(clean):
    with pytest.raises(InvalidState, match="overlapping"):
        clean.run(P["engineer"], "t:1", ids(clean)[1], data.FIRST)


def test_nothing_to_rebuild_without_a_fault(clean):
    with pytest.raises(InvalidState, match="nothing to replace"):
        clean.rebuild_set(P["audit"], data.SECOND, "sealed-set-3.0")


def test_a_set_with_personal_details_is_refused(a):
    items = copy.deepcopy(SECOND)
    items[4]["text"] += " Call 555-201-3344."
    with pytest.raises(InvalidRequest, match="phone number"):
        a.add_set("u-group-audit", "sealed-set-9.0", "final", items)


# The rule ----------------------------------------------------------------------------------------------------------


def test_rule_frozen_before_final_run(a):
    with pytest.raises(InvalidState, match="No rule is frozen"):
        a.run(P["engineer"], "t:1", ids(a)[0], data.FIRST)
    a.freeze_rule(P["risk"])
    assert a.freeze_rule(P["risk"])["replayed"]
    kinder = Assurance(a.db, rule=lambda: {**RULE, "floors_bp": {"overall": 9500, "critical": 8000}})
    with pytest.raises(InvalidState, match="changed after it was frozen"):
        kinder.run(P["engineer"], "t:2", ids(a)[0], data.FIRST)
    with pytest.raises(InvalidState, match="needs a new version"):
        kinder.freeze_rule(P["risk"])
    assert a.db.count("s29_reports") == 0


def test_final_set_scored_once(clean):
    i = ids(clean)[1]
    first = clean.run(P["engineer"], "t:1", i, data.SECOND)
    assert clean.run(P["engineer"], "t:1", i, data.SECOND)["replayed"] and not first["replayed"]
    with pytest.raises(InvalidState, match="needs a new sealed set"):
        clean.run(P["engineer"], "t:2", i, data.SECOND)


def test_a_version_is_not_judged_on_development_cases(clean):
    with pytest.raises(InvalidRequest, match="final set"):
        clean.run(P["engineer"], "t:1", ids(clean)[1], data.DEV)


# The verdict -------------------------------------------------------------------------------------------------------


def test_aggregate_98_with_failed_critical_subgroup_blocks(clean):
    i = ids(clean)[1]
    to_verdict(clean, i)
    s = clean.latest(i)["body"]["score"]
    assert [(s[k]["passed"], s[k]["cases"]) for k in ("overall", "critical")] == [(98, 100), (8, 10)]
    assert config()["attempt_cost_minor"] == {"1.1.0": 40, "1.2.0": 24}
    with pytest.raises(NotAuthorized, match="8 of 10"):
        clean.decide(P["risk"], "t:yes", i, "allowed", "It saves 40% on every attempt")
    clean.decide(P["risk"], "t:no", i, "refused", "Two large refunds were wrong")
    v = clean.verdicts(i)[0]
    assert v["verdict"] == "refused" and v["overall"] == {"passed": 98, "cases": 100} and v["critical"]["passed"] == 8


def test_the_cost_is_not_an_input_of_the_rule():
    given = data.answers("1.2.0", data.SECOND)
    assert sc.judge(sc.score(SECOND, given, 1), RULE) == sc.judge(sc.score(SECOND, given, 10 ** 6), RULE)


def test_a_check_during_the_run_stops_the_run(a):
    """A second worker finds the overlap while the first one is still scoring."""
    i, other = ids(a)[0], Assurance(Database(a.db.path))
    a.freeze_rule(P["risk"])

    def slow(version, set_id):
        assert other.check_set(P["audit"], set_id)["found"] == 7
        return data.answers(version, set_id)
    a.answers = slow
    try:
        with pytest.raises(InvalidState, match="overlapping cases"):
            a.run(P["engineer"], "t:1", i, data.FIRST)
        assert a.reports(i) == []
    finally:
        other.db.close()


def test_a_spoiled_set_never_supports_a_verdict(clean):
    r = {**clean.report(clean.reports()[0]["run_id"]), "status": "current"}
    assert clean.why_not_usable(r) == "The set has overlapping cases."


@pytest.mark.parametrize("key", ["invalid:s29-1.1.0-sealed-set-1.0", "gap:t:1", "received:CASE-290001"])
def test_a_caller_cannot_use_the_apps_own_keys(a, key):
    """Otherwise the team could take the key of the overlap check, and the check would fail for good."""
    i = ids(a)[0]
    a.freeze_rule(P["risk"])
    with pytest.raises(InvalidRequest, match="must not start"):
        a.run(P["engineer"], key, i, data.FIRST)
    a.run(P["engineer"], "t:1", i, data.FIRST)
    assert a.check_set(P["audit"], data.FIRST)["invalidated"] == ["s29-1.1.0-sealed-set-1.0"]


def more_critical(first, n):
    """A new sealed set with this many critical cases."""
    items = data.fresh(first, first)
    extra = [x for seed in range(1, 9) for x in data.fresh(seed, first + 100 * seed) if x["critical"]]
    return items + extra[:n - 10]


@pytest.mark.parametrize("critical, allowed", [(10, False), (72, False), (73, True)])
def test_a_refused_version_comes_back_only_with_73_critical_cases(a, critical, allowed):
    second_verdict_after_first(a)
    i, items = ids(a)[1], more_critical(291001, critical)
    a.answers = lambda version, set_id: right(items)
    a.add_set("u-group-audit", "sealed-set-3.0", "final", items)
    a.check_set(P["audit"], "sealed-set-3.0")
    assert a.last_check("sealed-set-3.0")["found"] == []
    a.run(P["engineer"], "t:again", i, "sealed-set-3.0")
    a.recommend(P["engineer"], "t:rec", i, "allow", "Fixed, and tested on new cases")
    if allowed:
        a.decide(P["risk"], "t:yes", i, "allowed", "Enough critical cases now")
        assert a.store.state(i) == "allowed"
    else:
        with pytest.raises(NotAuthorized, match=f"at least 73 critical cases.*{critical} of {critical}"):
            a.decide(P["risk"], "t:yes", i, "allowed", "All of them are right")


def second_verdict_after_first(a):
    first_verdict(a)
    second_verdict(a)


def test_whoever_prepared_the_test_set_cannot_decide(clean):
    i = ids(clean)[0]
    to_verdict(clean, i)
    clean.change_permission(P["committee"], "u-group-audit", "decide", True, "Stands in for a week")
    with pytest.raises(SeparationViolation, match="prepared its test set"):
        clean.decide(P["audit"], "t:audit", i, "allowed", "The set is clean, I made it")


@pytest.mark.parametrize("step", ["answer", "rebuild"])
def test_permission_taken_before_the_write_of_an_answer_or_a_set(a, monkeypatch, step):
    """The first look says yes. Then the permission ends, before anything is written."""
    if step == "answer":
        second_verdict_after_first(a)
        i = ids(a)[1]
        a.escalate(P["operator"], "t:appeal", i, "en", "Please look once more")
        about = a.appeals(i)[-1]["event_id"]
    else:
        a.check_set(P["audit"], data.FIRST)
    real, looks = a.store.holds, []

    def once(user_id, permission):
        looks.append(permission)
        return real(user_id, permission) and len(looks) == 1
    monkeypatch.setattr(a.store, "holds", once)
    with pytest.raises(RoleViolation):
        if step == "answer":
            a.answer(P["committee"], "t:answer", i, about, "It stays refused")
        else:
            a.rebuild_set(P["audit"])
    monkeypatch.undo()
    assert a.appeals(i)[-1]["answer"] is None if step == "answer" else len(a.final_sets()) == 1


def test_the_answer_page_names_the_version_it_describes(a):
    from meridian.web.pages29 import AssuranceSite
    second_verdict_after_first(a)
    page = AssuranceSite().home(a)
    assert "98% right and 40% cheaper" in page and "No. Version 1.2.0 is refused" in page
    a.decide(P["risk"], "t:back", ids(a)[0], "refused", "One more failure turned up")
    page = AssuranceSite().home(a)
    assert "No. Version 1.1.0 is refused.</strong><p>It is right on 96 of 100 cases, and on 10 of 10 refunds" in page
    assert "cheaper. Would" not in page


def test_pages_say_when_a_verdict_no_longer_counts(a):
    from meridian.web.pages29 import AssuranceSite
    second_verdict_after_first(a)
    later = Assurance(a.db, scorer=lambda: "f" * 64)
    for page in (AssuranceSite().home(later), AssuranceSite().review(later)):
        assert "Allowed, but it no longer counts. The scoring code changed after the run." in page


def test_the_sealed_key_follows_the_ruling_on_ten_days():
    import re
    waits = [re.search(r"No settlement has arrived after (\d+) days", i["text"]) for i in SECOND]
    days = [int(w[1]) for w in waits if w]
    assert days and min(days) > 10


def test_engineering_and_authorization_are_different_identities(clean):
    i = ids(clean)[0]
    to_verdict(clean, i)
    with pytest.raises(SeparationViolation, match="cannot authorize"):
        clean.decide(P["engineer"], "t:own", i, "allowed", "I built it")
    for who in ("operator", "committee"):
        with pytest.raises(RoleViolation):
            clean.decide(P[who], f"t:{who}", i, "allowed", "Looks fine to me")
    with pytest.raises(SeparationViolation, match="may not hold"):
        clean.change_permission(P["committee"], "u-group-eng", "decide", True, "It would be faster")
    assert clean.verdicts() == []


def test_a_verdict_needs_a_recommendation(clean):
    i = ids(clean)[0]
    with pytest.raises(InvalidState, match="score and a recommendation"):
        clean.decide(P["risk"], "t:0", i, "refused", "Just to be safe")
    clean.run(P["engineer"], "t:1", i, data.SECOND)
    with pytest.raises(InvalidState, match="score and a recommendation"):
        clean.decide(P["risk"], "t:2", i, "allowed", "The numbers are fine")


def test_a_verdict_needs_a_checked_set(a):
    i = ids(a)[0]
    a.freeze_rule(P["risk"])
    a.run(P["engineer"], "t:1", i, data.FIRST)
    a.recommend(P["engineer"], "t:2", i, "allow", "97 of 100 is a pass")
    with pytest.raises(InvalidState, match="Nobody has checked the set"):
        a.decide(P["risk"], "t:3", i, "allowed", "The numbers are fine")


def test_new_version_needs_new_verdict(a):
    first_verdict(a)
    one, two = a.store.cases()
    assert a.verdict_for("1.1.0", one["artifact_hash"])["verdict"] == "allowed"
    assert a.verdict_for("1.2.0", two["artifact_hash"]) is None
    assert a.verdict_for("1.1.0", two["artifact_hash"]) is None


def test_data_policy_code_or_model_change_expires_the_result(a):
    first_verdict(a)
    v = a.verdicts()[0]
    assert a.standing(v) == "current"
    assert "scoring code changed" in Assurance(a.db, scorer=lambda: "f" * 64).standing(v)
    newer = Assurance(a.db, rule=lambda: {**RULE, "version": "assurance-rule-2.0"})
    assert a.verdict_for("1.1.0", "0" * 64) is None  # another model is another build
    a.add_set("u-group-audit", "sealed-set-3.0", "final", data.fresh(7, 290401))
    assert "cases changed" in a.standing(v)
    newer.freeze_rule(P["risk"])
    a.db.conn.execute("DROP TRIGGER s29_sets_no_delete")
    a.db.conn.execute("DELETE FROM s29_sets WHERE set_id = 'sealed-set-3.0'")
    assert "rule changed" in a.standing(v)
    assert a.verdict_for("1.1.0", v["artifact_hash"]) is None


def test_an_expired_verdict_is_history(a):
    first_verdict(a)
    v = a.verdicts()[0]
    a.store.clock.advance_past(v["expires_at"])
    assert a.standing(v) == "The verdict has expired."


def test_an_allowed_version_can_be_refused_later_and_the_last_verdict_counts(a):
    i = first_verdict(a)["case_id"]
    old = a.verdicts()[0]
    with pytest.raises(InvalidState, match="already has this verdict"):
        a.decide(P["risk"], "t:again", i, "allowed", "Still fine")
    a.decide(P["risk"], "t:stop", i, "refused", "A large refund went wrong in use")
    assert a.verdict_for("1.1.0", old["artifact_hash"])["verdict"] == "refused"
    assert a.standing(old) == "A later verdict replaced it."
    assert a.verdicts()[1]["reason"] == "A large refund went wrong in use"


def test_signed_reference_detects_tampering(a):
    first_verdict(a)
    v = a.verdicts()[0]
    assert is_signed(v)
    for change in ({"verdict": "refused"}, {"critical": {"passed": 9, "cases": 10}}, {"version": "1.2.0"},
                   {"disclosure": ""}, {"signature": "0" * 64}):
        assert not is_signed({**v, **change}) and "changed after it was signed" in a.standing({**v, **change})


def test_every_verdict_carries_its_limits_and_the_disclosure(a):
    first_verdict(a)
    v = a.verdicts()[0]
    assert v["disclosure"] == DISCLOSURE and "not independent assurance" in DISCLOSURE
    assert v["limits"][0] == "10 critical cases do not prove 95%. That takes 73 without a failure"
    assert "Only English was tested" in v["limits"]


# Permissions -------------------------------------------------------------------------------------------------------


def test_revoked_permission_blocks_action(clean):
    """Straight after, in the middle of a review, and for a second worker with its own connection."""
    i = ids(clean)[0]
    to_verdict(clean, i)
    other = Assurance(Database(clean.db.path))
    try:
        assert other.store.holds("u-group-risk", "decide")
        clean.change_permission(P["committee"], "u-group-risk", "decide", False, "Moves to another team")
        for worker in (clean, other):
            with pytest.raises(RoleViolation, match="give the verdict"):
                worker.decide(P["risk"], "t:late", i, "allowed", "I was nearly done")
        assert clean.verdicts() == []
        other.change_permission(P["committee"], "u-group-risk", "decide", True, "Back in the team")
        clean.decide(P["risk"], "t:now", i, "allowed", "Both floors are met")
    finally:
        other.db.close()


def test_permission_taken_between_the_first_look_and_the_write(clean, monkeypatch):
    """The answers take a while to score. The permission ends in that time, and nothing is stored."""
    i = ids(clean)[1]

    def slow(version, set_id):
        clean.change_permission(P["committee"], "u-group-eng", "run", False, "Taken back during the run")
        return data.answers(version, set_id)
    clean.answers = slow
    with pytest.raises(RoleViolation):
        clean.run(P["engineer"], "t:1", i, data.SECOND)
    assert clean.reports(i) == []


def test_other_divisions_and_unknown_requests_are_refused(a):
    with pytest.raises(TenantViolation):
        a.run(identify("u-analyst-1"), "t:1", ids(a)[0], data.FIRST)
    with pytest.raises(SeparationViolation):
        a.change_permission(P["committee"], "u-group-comm", "change_permissions", False, "Testing myself")
    with pytest.raises(InvalidRequest):
        a.change_permission(P["committee"], "u-analyst-1", "run", True, "Wrong division")
    with pytest.raises(InvalidRequest):
        a.change_permission(P["committee"], "u-group-eng", "fly", True, "No such thing")
    with pytest.raises(RoleViolation):
        a.freeze_rule(P["engineer"])
    assert a.db.count("s29_refusals") == 2


def test_nothing_can_be_edited_or_deleted(a):
    first_verdict(a)
    for table in ("s29_verdicts", "s29_reports", "s29_sets", "s29_rules", "s29_permissions", "assurance_events"):
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            a.db.conn.execute(f"DELETE FROM {table}")
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            a.db.conn.execute(f"UPDATE {table} SET ts = 'x'")


# Labels, appeals, repeats --------------------------------------------------------------------------------------------


def test_agreement_and_disagreement_log(a):
    x = a.labels()
    assert x["agreement"] == {"cases": 100, "agree": 92, "yes_a": 90, "yes_b": 88, "kappa": 0.592}
    assert len(x["disagreements"]) == 8 == x["waiting"] and all("synthetic" in n for n in x["annotators"])
    done = rule_on_labels(a)
    assert done["waiting"] == 0 and all(d["ruling"]["reason"] for d in done["disagreements"])
    one = done["disagreements"][0]
    with pytest.raises(InvalidState, match="already ruled"):
        a.adjudicate(P["audit"], one["item_id"], not one["ruling"]["enough"], "Changed my mind")
    with pytest.raises(NotFound, match="do not disagree"):
        a.adjudicate(P["audit"], "TSK-290001", True, "Both said yes")


def test_kappa_at_its_ends():
    a, b = {"x": True, "y": False}, {"x": False, "y": True}
    assert sc.agreement(a, a)["kappa"] == 1.0 and sc.agreement(a, b)["kappa"] == -1.0
    assert sc.agreement({"x": True}, {"x": True})["kappa"] is None
    with pytest.raises(ValueError, match="same cases"):
        sc.agreement(a, {"x": True})


def test_an_appeal_reaches_a_person_and_changes_no_verdict(a):
    i = ids(a)[1]
    with pytest.raises(InvalidState, match="no verdict to appeal"):
        a.escalate(P["operator"], "t:0", i, "en", "Please look at this")
    first_verdict(a)
    second_verdict(a)
    a.escalate(P["operator"], "t:1", i, "es", "Por favor, revisen esta decisión otra vez")
    mine = a.appeals(i)[-1]
    assert mine["lang"] == "es" and mine["answer"] is None
    with pytest.raises(RoleViolation):
        a.answer(P["operator"], "t:2", i, mine["event_id"], "I agree with myself")
    a.answer(P["committee"], "t:3", i, mine["event_id"], "We looked again, and it stays refused")
    assert a.appeals(i)[-1]["answer"] == "We looked again, and it stays refused" and a.store.state(i) == "refused"
    with pytest.raises(InvalidState, match="already answered"):
        a.answer(P["committee"], "t:4", i, mine["event_id"], "Another answer")
    with pytest.raises(InvalidRequest, match="en or es"):
        a.escalate(P["operator"], "t:5", i, "fr", "Encore une fois")


def test_the_same_request_twice_has_one_effect(a):
    i = first_verdict(a)["case_id"]
    n = a.db.count("assurance_events")
    again = a.decide(P["risk"], "demo:decide:1", i, "allowed", a.verdicts()[0]["reviewer_note"])
    assert again["replayed"] and a.db.count("assurance_events") == n and a.db.count("s29_verdicts") == 1
    with pytest.raises(ActionKeyConflict):
        a.decide(P["risk"], "demo:decide:1", i, "refused", "Another decision under the same key")
    assert a.check_set(P["audit"], data.SECOND)["replayed"] and a.db.count("s29_checks") == 2


def test_no_candidate_means_no_verdict_and_the_gap_is_on_record(clean):
    body = {**clean.store.cases()[0]["body"], "version": "9.9.9", "artifact_hash": "9" * 64}
    case = clean.store.open(body, "u-group-ops")
    with pytest.raises(InvalidState, match="There can be no verdict"):
        clean.run(P["engineer"], "t:1", case["case_id"], data.SECOND)
    assert clean.store.history(case["case_id"])[-1]["type"] == "not_scored"
    assert clean.store.state(case["case_id"]) == "waiting" and clean.verdict_for("9.9.9", "9" * 64) is None


def test_a_long_number_in_a_reason_is_not_stored(a):
    i = first_verdict(a)["case_id"]
    a.escalate(P["operator"], "t:1", i, "en", "The card 4111111111111111 was in the note")
    assert "4111111111111111" not in json.dumps(a.appeals(i))


# With Stage 22 -----------------------------------------------------------------------------------------------------


def test_verdict_feeds_stage22_gate(a):
    """Stage 22's own gate, with records made here."""
    from meridian.stages import s22_pipeline
    first_verdict(a)
    rows = a.verdicts()
    source = {"simulated_only": False, "problems": [], "records": rows}
    with s22_scenarios.sandbox(verdicts=lambda: source) as g:
        one = s22_pipeline.approve(g, "1.1.0")
        g.release(s22_pipeline.people()["operator"], one, "t:go")
        assert g.store.state(one) == "released"
        two = s22_pipeline.submit(g, "1.2.0")
        assert g.validate(s22_pipeline.people()["engineer"], two, "t:c")["open"] == ["assurance"]


@pytest.mark.parametrize("sid", s29_scenarios.STAGE_SCENARIOS)
def test_scenarios_25_26_27(sid):
    r = s29_scenarios.run(sid)
    assert r["passed"], r["differences"]
    assert r["baseline_unchanged"] and r["recovery"] and r["customer_impact"]


def test_the_stand_in_agrees_with_the_real_verdicts(a):
    """Stage 22 uses the stand-in on an empty folder, so both have to say the same."""
    first_verdict(a)
    second_verdict(a)
    old = json.loads(Path(paths.ROOT / "fixtures/upstream/stage-29/release_verdicts.json").read_text(encoding="utf-8"))
    keys = ("subject", "version", "artifact_hash", "verdict", "overall", "critical", "floors_bp", "reason",
            "expires_at")
    assert [{k: r[k] for k in keys} for r in old["records"]] == [{k: r[k] for k in keys} for r in a.verdicts()]
