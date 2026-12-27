"""AI Assurance Results Explorer: the saved results of Stage 29, read-only.

It reads committed files in `reports/stage-29/` and `exports/stage-29/`, the same ones the read-only snapshot is built
from. It calls no AI model, needs no key, runs no test and saves nothing. Run it:

    python -m pip install -r explorer/requirements.txt
    python -m streamlit run explorer/streamlit_app.py

Fictional company, synthetic data.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from explorer import figures as fx  # noqa: E402
from explorer.parts import decision, evidence_tab, footer, headline, md, rows, table, when, words  # noqa: E402
from explorer.real import pointer, real_tab  # noqa: E402

RUNS = {
    "s29-1.1.0-sealed-set-1.0": "1.1.0 on the first set (does not count)",
    "s29-1.1.0-sealed-set-2.0": "1.1.0, today's version",
    "s29-1.2.0-sealed-set-2.0": "1.2.0, 40% cheaper",
}
KINDS = {
    "action": "Refund, no refund or a person",
    "retrieval": "Which policy clause",
    "text": "Dispute reason, from a note",
    "voice": "Dispute reason, from a transcript",
    "code": "Edit of a matching rule",
}


def rate(x: dict[str, Any]) -> str:
    low, high = x["interval_bp"]
    return f"{x['passed']} of {x['cases']} ({low / 100:.1f}% to {high / 100:.1f}%)"


def amount(case: dict[str, Any]) -> str:
    """A question about a matching rule has no amount."""
    return "" if case["amount_minor"] is None else fx.money(case["amount_minor"], cents=True)


def answer_tab(figures: list[fx.Figure]) -> None:
    decisions = fx.records("decisions")
    say = "The average is better than today's, and it hides the two errors that cost most."
    st.warning(md(f"**{decisions[0]['recommendation']}** {say}"))
    headline(figures, "answer")
    pointer()
    st.subheader("The three recommendations")
    for d in decisions:
        with st.expander(md(f"{d['question']} {d['recommendation']}")):
            decision(d)
    st.caption(
        "One author wrote the assistant's answers, the test cases, the rule and the check. This is not independent "
        "assurance. The people who disagree and decide here are simulated. Dates follow a simulated calendar, in 2027."
    )


def scorecard_tab(figures: list[fx.Figure]) -> None:
    runs = {r["run_id"]: r for r in fx.report("scorecard")["runs"]}
    chosen = st.selectbox("Run", list(RUNS), index=2, format_func=RUNS.get, key="run")
    r = runs[chosen]
    if r["status"] == "invalidated":
        st.warning(f"This run does not count: {r['invalidated_reason']}.")
    st.markdown(f"**Under the rule:** {words(r['judged']['verdict'])}. {'. '.join(r['judged']['reasons'])}.")
    st.table(
        [
            {"Group": name, "Right": rate(x)}
            for name, x in (
                ("All cases", r["overall"]),
                ("Large refunds, $2,000 or more".replace("$", r"\$"), r["critical"]),
                ("All other cases", r["other"]),
                *((KINDS[k], x) for k, x in r["by_kind"].items()),
            )
        ]
    )
    st.caption("In brackets: the 95% Wilson interval. The answers are made up. Synthetic · unverified (assumption).")
    st.subheader("Where it was wrong")
    table(
        [
            {
                "Case": m["item_id"],
                "Asked": KINDS[m["kind"]],
                "Amount": amount(m),
                "Answer": words(m["answer"]) or "none",
                "Right answer": words(m["right_answer"]),
                "Large refund": "yes" if m["critical"] else "no",
            }
            for m in r["misses"]
        ]
    )
    rows(figures, "scorecard")


def sets_tab(figures: list[fx.Figure]) -> None:
    st.markdown(
        "The first test set held seven cases that had been used before or that repeat. Its result does not count. The "
        "report was kept, the set was rebuilt, and the version was scored again."
    )
    rows(figures, "sets")
    story = fx.report("story")
    table(
        [
            {"When (simulated)": when(x["ts"]), "Step": x["step"], "What happened": x["what"]}
            for x in story["incident_log"]
        ]
    )
    st.subheader("Look at the cases")
    cases = fx.report("final_set")["cases"]
    left, right = st.columns(2)
    kinds = left.multiselect("What is asked", list(KINDS), format_func=KINDS.get, key="kinds")
    large = right.checkbox("Only large refunds", key="large")
    shown = [c for c in cases if (not kinds or c["kind"] in kinds) and (not large or c["critical"])]
    st.caption(f"Showing {len(shown)} of {len(cases)} cases. Every name, amount and reference is made up.")
    table(
        [
            {
                "Case": c["item_id"],
                "Asked": KINDS[c["kind"]],
                "Amount": amount(c),
                "Text": c["text"],
                "Right answer": words(c["right_answer"]),
            }
            for c in shown
        ]
    )


def labels_tab(figures: list[fx.Figure]) -> None:
    rows(figures, "labels")
    st.subheader("Where they disagreed")
    table(
        [
            {
                "Case": x["item_id"],
                "Text": x["text"],
                "A: enough to answer": "yes" if x["a"] else "no",
                "B: enough to answer": "yes" if x["b"] else "no",
                "Ruling": "enough" if x["ruling"]["enough"] else "not enough",
                "Why": x["ruling"]["reason"],
            }
            for x in fx.report("labels")["disagreements"]
        ]
    )
    st.caption("Both annotators are synthetic, so this says nothing about real people.")


def gate_tab(figures: list[fx.Figure]) -> None:
    st.markdown(
        "Another project's release gate reads the verdict file. It must block a version without a verdict, and it must "
        "notice a file that somebody changed by hand."
    )
    rows(figures, "gate")
    drill = fx.report("gate_drill")
    names = {
        "with_the_real_file": "The real file",
        "after_one_changed_figure": "One figure changed",
        "after_changing_the_checksum_too": "The checksum changed as well",
    }
    st.table([{"File": name, **{f"Version {v}": x for v, x in drill[k]["says"].items()}} for k, name in names.items()])
    st.caption("Somebody who makes a new integrity code with the public key gets through. It is not a real signature.")


def stress_tab(figures: list[fx.Figure]) -> None:
    rows(figures, "stress")
    for r in fx.report("scenarios_observed")["results"]:
        reasons = ". ".join(r["observed"]["reasons"])
        st.markdown(md(f"**Scenario {r['scenario']}, {r['name']}.** {reasons}. {r['customer_impact']} {r['recovery']}"))
    st.caption("Not measured yet: how many wrong refunds a reviewer would catch, and any real case.")


def main() -> None:
    st.set_page_config(page_title="AI Assurance Results Explorer", page_icon="🔎", layout="wide")
    st.title("AI Assurance Results Explorer")
    st.markdown(
        "A cheaper version is right on 98 of 100 cases. Would you authorize it? These are the **saved results**. "
        "Nothing runs here, and every headline figure has a **Source** button."
    )
    st.info(
        "**Fictional company, synthetic data. This page calls no AI model.** The answers of both versions are made up, "
        "so their counts are not the accuracy of a model. Real models have their own tab. "
        "The assurance app itself runs on one computer and is not hosted."
    )
    figures = fx.load()
    tabs = st.tabs([*fx.GROUPS.values(), "Evidence"])
    shows = (answer_tab, real_tab, scorecard_tab, sets_tab, labels_tab, gate_tab, stress_tab, evidence_tab)
    for tab, show in zip(tabs, shows, strict=True):
        with tab:
            show(figures)
    footer()


main()
