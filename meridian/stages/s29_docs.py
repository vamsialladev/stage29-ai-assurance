"""The decision evidence of Stage 29, written from the saved results: `python -m meridian.stages.s29_docs`.

A test compares the files with the results, so a figure in them cannot go out of date unnoticed."""

from __future__ import annotations

import json
from typing import Any

from meridian import paths
from meridian.core.money import fmt
from meridian.stages.s22_config import check_claims
from meridian.stages.s28_docs import LATER, head, row
from meridian.stages.s29_config import DISCLOSURE, KINDS, SCORED, config

FOLDER = paths.ROOT / "docs" / "stages" / "29"
NOTE = f"> Independent case study on a fictional company. All data is synthetic. {DISCLOSURE}\n"


def of(r: dict[str, Any]) -> str:
    return f"{r['passed']} of {r['cases']}"


def span(r: dict[str, Any]) -> str:
    return f"{r['interval_bp'][0] / 100:.1f}% to {r['interval_bp'][1] / 100:.1f}%"


def assurance(ds: list[dict[str, Any]], verdicts: list[dict[str, Any]], runs: list[dict[str, Any]],
              m: dict[str, Any]) -> str:
    out = f"# Assurance decision\n\n{NOTE}\n{LATER}\n**Status: {ds[0]['approval_status']}**\n\n## The two verdicts\n\n"
    out += head("", *(f"Version {v['version']}" for v in verdicts), "Floor")
    good = {r["run_id"]: r for r in runs}
    mine = [good[v["run_id"]] for v in verdicts]
    out += row("All cases", *(f"{of(r['overall'])} ({span(r['overall'])})" for r in mine), "95%")
    out += row("Critical cases", *(f"{of(r['critical'])} ({span(r['critical'])})" for r in mine), "95%")
    out += row("All other cases", *(f"{of(r['other'])} ({span(r['other'])})" for r in mine), "none")
    out += row("Cost of an attempt", *(fmt(r["cost"]["attempt_minor"]) for r in mine), "does not decide")
    out += row("Verdict", *(f"**{v['verdict']}**" for v in verdicts), "")
    out += row("Integrity code", *(f"`{v['signature'][:16]}`" for v in verdicts), "")
    out += (f"\nIn brackets: the 95% Wilson interval. {SCORED} The integrity code shows a changed byte. It is not a "
            f"qualified signature.\n\nThe saving is {fmt(m['saving_on_the_set_minor'])} on these 100 cases, or "
            f"{fmt(m['saving_a_month_minor'], 0)} a month at {m['monthly_attempts']:,} attempts (projected). The "
            f"{m['wrong_large_refunds']} wrong refunds add up to {fmt(m['at_risk_minor'])}, before a person catches "
            "them.\n")
    for d in ds:
        out += f"\n## {d['decision_id']}: {d['question']}\n\n**{d['recommendation']}** {d['rationale']}\n\n"
        out += head("Option", "Decision", "Why")
        for a in d["alternatives"]:
            out += row(a["name"], "Chosen" if a["chosen"] else "Not chosen", a["reason"])
        out += (f"\n- **Disagreement (simulated):** {d['dissent']}\n- **For customers:** {d['customer_impact']}\n"
                f"- **We go back if:** {d['rollback_trigger']}\n"
                f"- **Who:** recommended by {d['recommender']}, to be decided by {d['approver']}, "
                f"run by {d['operator']}, appeals to {d['appeal_owner']}\n"
                f"- **Evidence:** {', '.join(d['evidence_ids'])}. Review on {d['review_date']}. "
                f"Ends {d['expiry'][:10]}\n")
    return out


def dataset_card(sets: dict[str, Any], story: dict[str, Any], cases: list[dict[str, Any]]) -> str:
    out = (f"# Dataset card\n\n{NOTE}\n## What it is\n\n100 made-up payment disputes, written by a small program from "
           f"seed {config()['seed']}, with one right answer each. The program and the answers have the same author. "
           "The right answers follow the made-up refund policy of Stage 24.\n\n"
           "All of them are in [`final_set.json`](../../../reports/stage-29/final_set.json).\n\n")
    out += head("What is asked", *(f"`{s}`" for s in sets["sets"]), "Example of a right answer")
    for k, text in KINDS.items():
        example = next(c for c in cases if c["kind"] == k)["right_answer"].replace("_", " ")
        out += row(text, *(s["coverage"]["kind"][k] for s in sets["sets"].values()), example)
    out += row("**Of these, critical**", *(s["coverage"]["group"]["critical"] for s in sets["sets"].values()),
               f"refund cases of {fmt(config()['critical_from_minor'], 0)} or more")
    out += row("**In Spanish**", *(s["coverage"]["language"]["es"] for s in sets["sets"].values()), "no cases")
    x = story["first"]["spoiled_set"]
    out += (f"\n## Overlap\n\nThe first set carried seven planted faults. The check found {len(x['found'])}. The set "
            "was rebuilt with seven new cases of the same kinds, and the first report was kept.\n\n")
    out += head("Case", "Problem", "Same as", "Alike")
    for f in x["found"]:
        out += row(f["item_id"], "also in development" if f["where"] == "development" else "repeat", f["same_as"],
                   f"{f['similar_bp'] / 100:.1f}%")
    out += (f"\nTwo cases count as the same when they share {x['limit_bp'] / 100:g}% or more of their five-character "
            f"pieces. In the rebuilt set the closest two different cases share {x['closest_bp'] / 100:.1f}%.\n\n"
            "## Why the critical cases were made here\n\nThe other stages publish too few.\n\n")
    out += head("Export", "Tasks", "Payment cases", "Of these, critical")
    for s, n in sets["published_elsewhere"].items():
        out += row(f"`{s}`", n["tasks"], n["payments"], n["critical"])
    acts = [c["right_answer"] for c in cases if c["kind"] == "action"]
    out += (f"\n## Gaps\n\n- In the {len(acts)} refund cases, the right answer is a refund in {acts.count('refund')} "
            f"and a person in {acts.count('hand_over')}. \"No refund\" is never the right answer.\n"
            "- In the rebuilt set, a missing settlement counts only after ten days, as the audit lead (simulated) "
            "ruled. Some development cases are older than that ruling and do not follow it.\n")
    return out + ("- **Voice** means typed transcripts. No sound was used.\n- **Code** means one-line "
                  "edits "
                  "of a matching rule. Nothing is run.\n- **Spanish** has no cases. Scenario 27 tests the language "
                  "rule "
                  "with made-up counts.\n- The sentences come from a few patterns, so they are more alike than real "
                  "notes.\n- The same case told in other words would not be found by the overlap check.\n- A search "
                  "for "
                  "email addresses, phone numbers and long numbers found nothing.\n")


def timeline(story: dict[str, Any], log: list[dict[str, Any]]) -> str:
    x = story["first"]["spoiled_set"]
    out = (f"# Incident timeline: the first test set was spoiled\n\n{NOTE}\n**What happened:** {len(x['found'])} of "
           f"100 "
           f"test cases overlapped. {x['reason'].capitalize()}. One result rested on them. No version had been allowed "
           "on it.\n\n## Timeline (simulated)\n\n")
    out += head("Time", "Step", "What")
    for e in log:
        out += row(e["ts"][11:16], e["step"], e["what"])
    return out + (
        "\n## Impact\n\n| Who | Impact |\n|---|---|\n| Customers | none. Nothing was released on the first result |\n"
        "| The team | one result lost, and one more run |\n| Earlier verdicts | none existed |\n\n"
        "## The message we would send (prepared, not sent)\n\n"
        "> To the engineering lead and the payments operations manager. The first test of version 1.1.0 does not "
        "count. "
        f"{len(x['found'])} of its 100 cases overlapped, so the result could look better than it is. We kept the "
        f"report, "
        "replaced those cases and tested again. No customer is affected. Questions go to the group audit lead.\n\n"
        "## What we changed\n\nA verdict now needs an overlap check that found nothing. The app refuses one without it "
        "(`test_a_verdict_needs_a_checked_set`), also when two people work at the same moment "
        "(`test_a_check_during_the_run_stops_the_run`).\n")


def build() -> dict[str, str]:
    def load(folder: Any, name: str) -> Any:
        return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    exp, rep = paths.exports(29), paths.reports(29)
    card, story = load(rep, "scorecard"), load(rep, "story")
    out = {"ASSURANCE_DECISION.md": assurance(load(exp, "decisions")["records"],
                                              load(exp, "release_verdicts")["records"], card["runs"], card["money"]),
           "DATASET_CARD.md": dataset_card(load(rep, "datasets"), story, load(rep, "final_set")["cases"]),
           "INCIDENT_TIMELINE.md": timeline(story, story["incident_log"])}
    for text in out.values():
        check_claims(text)
    return out


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, text in build().items():
        (FOLDER / name).write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote docs/stages/29/{name}")


if __name__ == "__main__":
    main()
