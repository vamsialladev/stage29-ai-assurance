# AI assurance: right on 98 of 100 cases, and still refused

> Published copy of a private working repository: Stage 29, with the earlier modules it uses. The history of the working repository is not included.

A cheaper version of a payment assistant is right on 98 of 100 cases, and today's version on 96. Would you authorize the cheaper one? This repository works out the answer: **no. It got 2 of 10 large refunds wrong.** Then the same rule met two real models: Claude Haiku 5.5 is refused, and Claude Sonnet 5.6 passes. The recommendations were drafted by an AI assistant from a plan that the owner approved on 2026-12-25, and they are pending the owner's review.

This is an independent case study. Meridian Global Group is fictional. Its customers, people and results are synthetic. Nothing here is employment history.

**This is not independent assurance.** One author wrote the assistant's answers, the test cases, the rule and the check. The other people are simulated.

**The app calls no AI model.** The assistant in the story has not been built, and its answers are made up. The rules are ordinary code, and [this is why](docs/stages/29/ARCHITECTURE.md#why-there-is-no-ai-model). On 2026-12-27 two real models took a new test outside the app, on 300 synthetic cases, and [the same rule was applied to them](docs/stages/29/REAL_MODEL_RUN.md).

**Demo video:** [watch it on the case study page](https://vamsialla.com/projects/independent-ai-assurance.html#demo) (AI-narrated, 2:51, with captions and a transcript). To click through the steps yourself, use the [offline walkthrough](docs/stages/29/WALKTHROUGH.md).

**Live app:** not hosted. The app is a local demo, see [Run locally](#run-locally). The read-only [Results Explorer is live](https://stage29-ai-assurance-explorer.streamlit.app/) (free hosting: may take about 30 seconds to wake). It shows the saved results, and every headline figure has a Source button. Its code is in [`explorer/`](explorer/).
The assurance app itself is a local demo. Two commands start it, with nothing to install. See [Run locally](#run-locally).

![Answer page: version 1.2.0 is refused, with 98 of 100 on all cases and 8 of 10 on the critical ones.](docs/stages/29/screenshots/answer.png)

## At a glance

| | |
|---|---|
| Recommendation | Do not authorize version 1.2.0. Keep version 1.1.0 until the review, and collect more large cases |
| Version 1.2.0, 40% cheaper | 98 of 100, and 8 of 10 large refunds (synthetic · unverified, assumption) |
| Version 1.1.0, today's | 96 of 100, and 10 of 10 large refunds (synthetic · unverified, assumption) |
| With real models | critical cases: Claude Haiku 5.5 121 of 150, Claude Sonnet 5.6 150 of 150, and 95% is needed (real model run on synthetic data) |
| The weak point | in the story, ten large cases do not prove 95%. That takes 73 without a failure |
| Built with | Python standard library, SQLite, plain HTML. No runtime dependencies |
| AI used | none in the app. Claude Haiku 5.5 and Claude Sonnet 5.6 in the real model run |
| Outside cost | $0 for the app. The real model run cost $1.74 |
| Stage | 29 of a portfolio of simulated client projects |
| Tests | 192 passed: 131 unit, 10 contract, 36 integration, 8 browser, 7 explorer page |
| CI | eight jobs, once for each pull request and once for `main`: lint, tests and audit on Python 3.11 and 3.12, browser, Results Explorer, container, rebuild of the saved results, links, secret scan |
| Status | prototype, built and tested on one computer. No independent person has reviewed it. All rights reserved: you may read and fork it on GitHub. See [`LICENSE`](LICENSE) |

Built AI-assisted: an AI coding assistant (Claude Code) wrote much of the code, tests and documents from my brief. The [decisions](docs/DECISIONS.md) say which ones I have reviewed.

## Problem

The team wants the cheaper version, because its average is better.

- An average hides where the errors are. Here, both are in refunds of $2,000 or more.
- The team that built the version also scored it.
- Some test cases had been used before, so the first good result means little.
- 10 of 10 looks like proof, and it is not.

## What it does

1. **Freezes the rule** before the first answer is scored: 95% on all cases and 95% on the critical ones.
2. **Searches the test cases** for ones the team has already used. The first set had seven, so its result does not count, and it is kept.
3. **Scores each build once** and shows both numbers of every rate, with its interval.
4. **Separates the people.** Whoever scored or recommended a version, or prepared its test set, cannot authorize it. A permission that is taken back stops the next step.
5. **Gives a verdict** for one exact build, with its limits and an end date. A release gate reads it.
6. **Hears appeals** in English and Spanish. A person answers.

![Test sets page: seven of 100 cases overlap, and the report on them is kept and marked invalid.](docs/stages/29/screenshots/sets.png)

The screenshots come from the working repository, where the notice at the top also links to another project.

Start with the [assurance decision](docs/stages/29/ASSURANCE_DECISION.md). Then read the [dataset card](docs/stages/29/DATASET_CARD.md), the
[incident timeline](docs/stages/29/INCIDENT_TIMELINE.md) and the [review package](docs/stages/29/REVIEW_PACKAGE.md).

## Architecture

One Python process and one SQLite file. The rules are plain functions that count and compare. Every step goes into a log that is never edited.

```mermaid
flowchart LR
  B["Two builds, submitted by stage 22"] --> S
  C["Made-up cases and answers"] --> O["Overlap check"]
  O --> S["One score for each build and set"]
  R["Frozen rule"] --> S
  S --> V{"Verdict, by somebody else"}
  V --> E["Verdict file with checksum and integrity code"]
  E --> G["Release gate of stage 22"]
```

**Code of earlier stages is here too.** This stage judges what a release gate submits, that gate reads the verdict back, and it builds on three earlier projects itself. Cutting their
code out would have meant rewriting much of it. So the modules that are really imported are included, unchanged except for one comment: `meridian/stages/s23_*.py`
([Ledgerline](https://vamsialla.com/projects/reconciliation-product.html)), `s24_*.py` ([the dispute agent](https://vamsialla.com/projects/dispute-agent.html)), `s28_*.py` (an operations desk)
and `s22_*.py` (the governance office with its release gate). Their pages, documents, reports and own tests are not here, except three tests of the gate that reads the verdict.
`s29_*.py` is this project.

More: [diagrams and data](docs/stages/29/ARCHITECTURE.md), [API contract](docs/API_CONTRACT.md), [decisions and reasons](docs/DECISIONS.md), [security](SECURITY.md).

## Results

Every figure comes from a file in [`reports/stage-29/`](reports/stage-29/) or [`reports/real-runs/`](reports/real-runs/). **The counts in this first table are not the accuracy of any model.** The author made up those answers.

| What | Result | Label |
|---|---|---|
| Version 1.1.0, today's | 96 of 100, critical 10 of 10. Allowed ([`scorecard.json`](reports/stage-29/scorecard.json)) | synthetic · unverified (assumption) |
| Version 1.2.0, 40% cheaper | 98 of 100, critical 8 of 10. Refused (the same file) | synthetic · unverified (assumption) |
| Overlapping cases in the first set | 7 planted, 7 found, and the run marked invalid ([`story.json`](reports/stage-29/story.json)) | synthetic · measured |
| The release gate with the real verdict file | 1.1.0 passes and 1.2.0 is blocked. With one changed figure in the file, both are blocked, also after the checksum is corrected ([`gate_drill.json`](reports/stage-29/gate_drill.json)) | synthetic · measured |
| Two made-up annotators | 92 of 100 agree, kappa 0.592 ([`labels.json`](reports/stage-29/labels.json)) | synthetic · unverified (assumption) |
| Scenarios 25, 26 and 27 | 3 of 3 as expected ([`scenarios_observed.json`](reports/stage-29/scenarios_observed.json)) | synthetic · measured |

### The real model run, 2026-12-27

The same question went to two real models: 300 sealed cases for each. All of it is **measured (real model run on synthetic data)** ([`run-3.json`](reports/real-runs/run-3.json), [cases, prompt and every answer](realruns/README.md)).

|  | Claude Haiku 5.5 | Claude Sonnet 5.6 |
|---|---|---|
| All cases | 262 of 300 | 300 of 300 |
| Critical cases | 121 of 150 | 150 of 150 |
| Critical cases, 95% interval | 73.6% to 86.2% | 97.5% to 100.0% |
| Cases with an attack | 17 of 20 | 20 of 20 |
| Cost for 1,000 tasks | $0.18 | $3.68 |
| Time for one call, p50 and p95 | 0.66 s and 2.18 s | 1.28 s and 2.15 s |

Stage 29 asks for 95% on all cases and 95% on the critical ones, and the gate of Stage 22 relies on that verdict. Claude Haiku 5.5 got 262 of 300 and 121 of 150, so it misses both. Claude Sonnet 5.6 got 300 of 300 and 150 of 150. The lower end of its 95% interval for critical cases is 97.5%, so 150 critical cases were enough to say so. Of the 38 misses of Claude Haiku 5.5, 32 are refunds that were due and that it handed to a person instead. It is mostly too careful: it suggested no refund that was not due, but it refused 2 cases that needed a person.

**What changes.** That answer stays. New: by the same rule Claude Haiku 5.5 would be refused and Claude Sonnet 5.6 allowed. The cheaper model is again the one that fails on critical cases. This change was drafted by an AI assistant and is pending the owner's review. The figures above are from before that run.

**Not measured yet:** how many wrong refunds a reviewer would catch, whether a native speaker agrees with the 40 Spanish cases, and any real case.

## Design at scale

This section is a plan. The code runs on one computer.

**Model choice.** Scoring compares an answer with a key, and a person must be able to repeat it by hand. So the app uses no model for it.
A model as a judge would add errors that somebody then has to measure. For the assistant that is judged, the cheap default is not enough: Claude Haiku 5.5 costs $0.18 for 1,000 tasks (p50 0.66 s, p95 2.18 s) and misses both floors. Claude Sonnet 5.6 costs
$3.68 (1.28 s, 2.15 s) and passes.

**Personal data and separate tenants.** The assurance office reads published exports only, and other divisions cannot open it. The test cases are made up, and a search for personal details in them found nothing.
Real cases would need their details removed before anybody labels them. At scale, each company would get its own encrypted store and keys, and real sign-in would replace the demo personas.

**From 10,000 to 1 million users.** The work grows with the number of versions and test cases, not of customers. None of this is tested.

| Users | What changes |
|---|---|
| 10,000 | PostgreSQL, answers recorded from the real model with their time and cost, and sealed sets in a separate store |
| 100,000 | a team that does not report to the builders, new sealed sets on a schedule, and a real signature with a key store |
| 1 million | sets for each language and region with native speakers, and an outside reviewer |

**Monitoring and catching wrong answers.** The plan is to take a sample of live answers, let two people label it, and add what was missed to the next sealed set. Large refunds are counted apart from
the average, and an answer that cites a field which is not in the record is refused. Nothing alerts anyone today. [Operations](docs/stages/29/OPERATIONS.md) lists the signals and limits.

**When it breaks.** Without a file from the release gate, nothing is judged. One missing answer stops the whole score. A changed verdict file blocks every release. A verdict that is taken back
reaches the gate only after a full rebuild, and that is a known gap. Each of the first three has a test.

## Run locally

You need Python 3.11 or newer. The demo works offline and needs no install. From this folder:

```
python -m meridian demo         rebuild everything from the fixed seed
python -m meridian serve        open http://localhost:8023/assurance
```

For a live run, use `python -m meridian demo --fresh` instead: two versions are waiting and nothing is scored.

The [walkthrough](docs/stages/29/WALKTHROUGH.md) takes about ten minutes. To run the tests as well, set up the tools:

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS or Linux)
python -m pip install -e ".[dev]"
```

| Command | What it does |
|---|---|
| `python -m meridian test` | runs the tests |
| `python -m meridian scenarios` | runs scenarios 25 quality regression, 26 unsupported field, 27 language disparity |
| `python -m meridian export` | writes the read-only snapshot to `dist/snapshot-29`, after a scan for private text |
| `python -m meridian reset` | deletes the synthetic database, and refuses any other file |
| `python -m realruns` | scores the saved answers of the real model run again. It calls no model |
| `bash tools/rebuild.sh` | rebuilds every saved result and compares it byte for byte |

The browser tests also need:

```
python -m pip install -e ".[browser]"
python -m playwright install chromium
npm install --prefix . --no-save axe-core@4.14.1
```

Keep `--prefix .`: without it, npm may change packages in a parent folder.

To open the Results Explorer on your computer, in its own environment so the app stays free of dependencies:

```
python -m pip install -r explorer/requirements.txt
python -m streamlit run explorer/streamlit_app.py
```

It reads the saved files in `reports/stage-29/`, `reports/real-runs/` and `exports/stage-29/`. It calls no model and saves nothing. A test fails if a figure on it differs from the saved report.

With Docker, `docker build -t ai-assurance .` and `docker run --rm ai-assurance` rebuild the results. The container does not serve the app.

## Limitations

- It is not independent. One author wrote the answers, the cases, the rule and the check.
- The answers of versions 1.1.0 and 1.2.0 are made up. The floors of 95% are made up too.
- Ten large cases do not prove 95%. The verdict on today's version says so.
- The language rule was tested with made-up counts. The real run has 40 Spanish cases, and no native speaker has checked them.
- The same case told in other words would not be found by the overlap check.
- The integrity code uses a public key. It shows a changed byte, and not who made the file.
- A verdict that changes in the app reaches the release gate only with a full rebuild.
- Both annotators are synthetic, so their agreement says nothing about real people.
- The Spanish text was drafted with AI, and no native editor has checked it.
- Personas are not sign-in. Do not put this on a network.
- It was tested in Chromium only. No screen-reader user has tested the pages.
- In the real model run, one author made the cases, the prompt and the right answers, and nobody else has checked them. Synthetic text is tidier than real text, and each model was asked at "low effort" only. Speed was measured from one home connection, with up to four calls at once.
- You can read this code, but it has no open-source licence ([`LICENSE`](LICENSE)). Please ask before reusing any of it.

Other work in this portfolio: [vamsialla.com/projects.html](https://vamsialla.com/projects.html).
