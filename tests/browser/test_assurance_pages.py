from __future__ import annotations

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.browser
AXE = Path(os.environ.get("AXE_PATH", Path(__file__).parents[2] / "node_modules/axe-core/axe.min.js"))
ENG, RISK, OPS, AUDIT, COMM = "u-group-eng", "u-group-risk", "u-group-ops", "u-group-audit", "u-group-comm"
ONE, TWO = "/assurance/case/CASE-290001", "/assurance/case/CASE-290002"
PAGES = [("/assurance", COMM), ("/assurance/scorecard", RISK), ("/assurance/review", ENG), ("/assurance/runs", AUDIT),
         ("/assurance/labels", AUDIT), ("/assurance/access", COMM), (ONE, RISK), (TWO, ENG),
         ("/assurance/appeal/en/CASE-290002", ENG), ("/assurance/appeal/es/CASE-290002", OPS)]


def press(page, form, nth=0):
    at = page.locator(f"form[data-api$='{form}']").nth(nth)
    at.locator("[role=status]").evaluate("e => { e.textContent = '' }")  # or a second press reads the first answer
    at.locator("button[type=submit]").click()
    expect(at.locator("[role=status]")).not_to_be_empty()
    return at.locator("[role=status]").inner_text()


def ready(app):
    """1.2.0 is scored and recommended, and waits for its verdict."""
    from meridian.stages.s29_data import SECOND
    from meridian.stages.s29_pipeline import case_of, clean_set, people
    a, p = app.assurance, people()
    clean_set(a)
    i = case_of(a, "1.2.0")
    a.run(p["engineer"], "b:1", i, SECOND)
    a.recommend(p["engineer"], "b:2", i, "allow", "It costs 40% less")
    return a, i


def test_from_an_unfrozen_rule_to_a_refusal(assurance_day, open_page):
    """The path of the walkthrough."""
    page = open_page(ONE, ENG)
    assert page.locator("form[data-api$='/runs']").count() == 0
    page = open_page("/assurance/review", RISK)
    assert "Not frozen yet" in page.inner_text("main") and press(page, "/rules/freeze") == "Saved."
    assert press(open_page(ONE, ENG), "/runs") == "Saved."
    assert press(open_page("/assurance/runs", AUDIT), "/sets/check") == "Saved."
    page = open_page("/assurance/runs", AUDIT)
    assert "7 of 100 cases overlap" in page.inner_text("main") and "marked invalid" in page.inner_text("main")
    assert press(page, "/sets/rebuild") == "Saved."
    page = open_page("/assurance/runs", AUDIT)
    assert press(page, "/sets/check") == "Saved."
    assert press(open_page(TWO, ENG), "/runs") == "Saved."
    page = open_page(TWO, ENG)
    page.fill("#why", "It is right more often and costs less")
    assert press(page, "/recommendations") == "Saved."
    page = open_page(TWO, ENG)
    assert page.locator("form[data-api$='/verdicts']").count() == 0
    assert "somebody else must decide" in page.inner_text("main")
    page = open_page(TWO, RISK, expect_errors=True)
    page.fill("#yes", "The average is better than today")
    assert "8 of 10" in press(page, "/verdicts")
    page.fill("#no", "Two large refunds were wrong")
    assert press(page, "/verdicts", 1) == "Saved."
    assert open_page(TWO, OPS).inner_text("[data-state-text]") == "Refused"


def test_both_counts_are_on_the_first_screen(assurance_site, open_page):
    page = open_page("/assurance", RISK)
    text = page.inner_text("main")
    assert "No. Version 1.2.0 is refused." in text and "98 of 100" in text and "8 of 10" in text and "10 of 10" in text
    notice = page.locator(".notice")
    assert "not independent assurance" in notice.inner_text() and notice.bounding_box()["y"] < 200


def test_keyboard_language_and_escalation(assurance_day, open_page):
    """The review and the appeal with the keyboard only, in both languages, up to a person's answer."""
    a, i = ready(assurance_day[1])

    def tab_to(page, selector):
        for _ in range(70):
            page.keyboard.press("Tab")
            if page.evaluate("s => document.activeElement.matches(s)", selector):
                assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none"
                return
        raise AssertionError(f"Tab never reached {selector}")
    page = open_page(f"/assurance/case/{i}", RISK)
    tab_to(page, "#no")
    page.keyboard.type("Two large refunds were wrong")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(page.locator("form[data-api$='/verdicts'] [role=status]").nth(1)).to_have_text("Saved.")
    for lang, words, said in (("en", "Please look again", "We have your appeal"),
                              ("es", "Revisen esto otra vez", "Recibimos su apelación")):
        page = open_page(f"/assurance/appeal/{lang}/{i}", OPS)
        assert page.get_attribute("html", "lang") == lang
        tab_to(page, "#text")
        page.keyboard.type(words)
        page.keyboard.press("Tab")
        page.keyboard.press("Enter")
        expect(page.locator("form [role=status]")).to_contain_text(said)
    page = open_page(f"/assurance/case/{i}", COMM)
    page.locator("form[data-api$='/appeals/answer'] textarea").first.fill("We looked again. It stays refused")
    assert press(page, "/appeals/answer") == "Saved."
    page = open_page(f"/assurance/appeal/en/{i}", OPS)
    assert "We looked again. It stays refused" in page.inner_text("main")
    assert "Waiting for an answer." in page.inner_text("main")


def test_a_permission_taken_back_stops_an_open_page(assurance_day, open_page):
    a, i = ready(assurance_day[1])
    waiting = open_page(f"/assurance/case/{i}", RISK, expect_errors=True)
    waiting.fill("#no", "Two large refunds were wrong")
    page = open_page("/assurance/access", COMM)
    form = page.locator("form", has=page.locator("input[value=decide]"))
    form.locator("textarea").fill("Moves to another team")
    form.locator("button").click()
    expect(form.locator("[role=status]")).to_have_text("Saved.")
    assert "do not hold the permission to give the verdict" in press(waiting, "/verdicts", 1)
    assert a.verdicts() == []


@pytest.mark.parametrize("width", [375, 1280])
def test_assurance_pages_at_two_widths_without_errors(assurance_site, open_page, width):
    for path, user in PAGES:
        page = open_page(path, user, width)
        assert page.evaluate("document.documentElement.scrollWidth") <= width, f"{path} scrolls sideways at {width}"
        assert page.locator("h1").count() == 1, path


@pytest.mark.parametrize("dark", [False, True])
def test_assurance_pages_pass_axe(assurance_site, open_page, dark):
    if not AXE.exists():
        pytest.skip("axe-core is not installed; set AXE_PATH")
    for path, user in PAGES:
        page = open_page(path, user, dark=dark)
        page.evaluate(AXE.read_text(encoding="utf-8"))
        found = page.evaluate("axe.run().then(r => r.violations.map(v => v.id + ': ' + v.nodes[0].html))")
        assert found == [], f"{path}: {found}"
