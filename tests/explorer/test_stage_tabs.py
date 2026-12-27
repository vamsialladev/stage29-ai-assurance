"""What is particular to this explorer: the pickers, and what it says about itself."""

from __future__ import annotations

from test_app import page, text  # noqa: F401


def test_the_run_that_does_not_count_says_so(page):  # noqa: F811
    assert not any("This run does not count" in w.value for w in page.warning)
    page.selectbox(key="run").set_value("s29-1.1.0-sealed-set-1.0").run()
    assert not page.exception and any("This run does not count" in w.value for w in page.warning)


def test_the_cases_can_be_filtered(page):  # noqa: F811
    page.checkbox(key="large").check().run()
    assert not page.exception and "Showing 10 of 100 cases." in text(page)
    page.multiselect(key="kinds").set_value(["code"]).run()
    assert not page.exception and "of 100 cases." in text(page)


def test_it_never_claims_to_be_independent(page):  # noqa: F811
    assert "This is not independent assurance." in text(page)
    assert "their counts are not the accuracy of a model" in page.info[0].value
