"""The tab about the real model run. It reads the saved run in `reports/real-runs/`, and calls no model."""

from __future__ import annotations

import streamlit as st

from explorer import figures as fx
from explorer.parts import REPO, md, rows

SUMMARY = fx.data("reports/real-runs/summary.json")
STAGE = SUMMARY["stages"]["29"]
RUN = SUMMARY["runs"]["3"]
NAMES = SUMMARY["models"]
SINCE = f"{SUMMARY['label']}, {SUMMARY['days'][0]}"


def pointer() -> None:
    """On the first tab: what came later, in two sentences."""
    st.info(
        md(
            f"**Later, with real models:** {STAGE['short']} This changed or added to the advice. See the tab "
            f"**{fx.GROUPS['real']}**. The other tabs show the simulated results from before that run."
        )
    )


def speed(model: str) -> dict[str, str]:
    use, paid = fx.data(RUN["report"])["models"][model]["usage"], RUN["usage"][model]
    return {
        "Model": NAMES[model],
        "Calls that came back": f"{paid['calls_answered']:,}",
        "Lost calls": str(paid["calls_lost"]),
        "Cost for 1,000 tasks": md(f"${paid['microusd_per_1000_tasks'] / 1e6:.2f}"),
        "Cost of those calls": md(f"${paid['cost_microusd'] / 1e6:.2f}"),
        "p50": f"{use['p50_ms'] / 1000:.2f} s",
        "p95": f"{use['p95_ms'] / 1000:.2f} s",
    }


def real_tab(figures: list[fx.Figure]) -> None:
    st.warning(md(f"**{STAGE['short']}**"))
    st.markdown(
        f"The same question went to two real models, with {RUN['cases']} sealed cases. The figures on this tab are "
        f"**{SINCE}**. The figures on the other tabs are from before that run."
    )
    rows(figures, "real")
    st.table([dict(zip(("Result", *NAMES.values()), map(md, r), strict=True)) for r in STAGE["table"]])
    st.markdown(md(STAGE["finding"]))
    st.subheader("What it cost, and how long it took")
    st.table([speed(m) for m in NAMES])
    st.caption(
        "Half of the calls came back within p50, and 95% within p95. Measured from one home connection, with up to "
        "four calls at once."
    )
    st.subheader("What changes")
    left, right = st.columns(2)
    left.markdown(md(f"**Before**  \n{STAGE['before']}"))
    right.markdown(md(f"**Now**  \n{STAGE['after']}"))
    st.markdown(md(f"**Where it stands**  \n{SUMMARY['status']} It concerns {' and '.join(STAGE['decisions'])}."))
    st.subheader("Limits")
    st.markdown(md(f"- {STAGE['limits']}\n- {SUMMARY['limits']}"))
    st.markdown(
        f"[The run]({REPO}/blob/main/{RUN['report']}) · [Cases, prompt and every answer]({REPO}/tree/main/realruns) · "
        f"[The note]({REPO}/blob/main/docs/stages/29/REAL_MODEL_RUN.md)"
    )
