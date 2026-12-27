# Architecture

The bank is fictional and the data is synthetic. The assistant that is judged here has not been built, and its answers are made up. One author wrote the assistant's answers, the
test cases and the review. It is not independent assurance.

The rules are plain functions: `s29_score.py` counts and judges, `s29_data.py` writes the cases and searches them for overlap. `s29_assurance.py` reads the records, asks for the
permission and writes each step to a log that is never edited. The choices behind it are [D-97 to D-105](../../DECISIONS.md#stage-29-assurance).

## Why there is no AI model

**Later, on 2026-12-27, two real models were asked this stage's question:** [what they did, and what changes](REAL_MODEL_RUN.md). The app still calls none.

Scoring compares an answer with a key. A person must be able to repeat it by hand and get the same count. A model as a judge would add errors that somebody then has to measure.
No hosted model scores anything here. Two were tested on 2026-12-27, beside the app ([result](REAL_MODEL_RUN.md)).

## Context

```mermaid
flowchart LR
  s22["Stage 22<br/>two builds to judge"] --> run
  made["Made-up cases<br/>and answers"] --> check
  subgraph app["Assurance office, on this computer only"]
    check["Overlap check"] --> run["One score<br/>for each build and set"]
    rule["Frozen rule"] --> run
    run --> card["Scorecard by group"]
    card --> verdict{"Verdict"}
  end
  eng["Engineering lead"] -->|recommends| verdict
  risk["Model risk officer"] -->|allows or refuses| verdict
  verdict --> out["exports/stage-29"]
  out --> gate["Stage 22's release gate"]
  out -.->|planned| later["Stages 27 and 30"]
```

## From a good average to a refusal

```mermaid
sequenceDiagram
  participant E as Engineering lead
  participant S as Server
  participant R as Model risk officer
  participant G as Stage 22's gate
  R->>S: freeze the rule
  E->>S: score 1.2.0 on the sealed set
  S-->>E: 98 of 100, critical 8 of 10
  E->>S: recommend it, it costs 40% less
  E->>S: authorize it
  S-->>E: refused, it must be somebody else
  R->>S: authorize it
  S-->>R: refused, the critical floor is missed
  R->>S: refuse it
  S->>S: keep the verdict with its integrity code
  G->>S: read the verdict file
  S-->>G: refused, the release stays blocked
```

## The rule

| Part | Limit | If it is missed |
|---|---|---|
| All cases | 95%, on at least 100 cases | refused |
| Critical cases: refund cases of $2,000 or more | 95%, on at least 10 cases | refused |
| Cited fields | every field exists in the record | refused |
| Languages | at most 5 points apart | refused |
| Cost and speed | shown | do not decide |

The floors are made up. The limits compare counts. The scorecard also shows the 95% Wilson interval, because 10 of 10 looks better than it is. It takes 73 cases without a failure
before that interval clears 95%.

## When a verdict stops counting

| What changes | What happens |
|---|---|
| The build: model, prompt, rules or tools | another hash, so there is no verdict for it |
| A newer final set is added | every older verdict stops counting, also the one of the version in use |
| A new version of the rule is frozen | the same. A changed setting stops new scores, but ends no verdict until somebody freezes it |
| The scoring code, `s29_score.py` | the same. A change in the file that writes the cases is not noticed |
| The test set turns out to overlap | the run is marked invalid, and so is every verdict on it |
| The end date passes | the verdict has expired. It ends on 2027-07-05 |
| One byte of the record | the integrity code no longer fits, here and in Stage 22's gate |

The page says why a verdict stopped. **All of this happens in the app.** The exported file stays as it is until the next export, so Stage 22 goes on reading the old verdict. Only the end date and the build are checked there again.

A version that was refused, or a new one beside an allowed one, also needs 73 critical cases without a failure. The app checks that.

## Data in and out

- **In:** [`release_candidates`](../../../exports/stage-22/release_candidates.json) of Stage 22, with every checksum tested. If the file is missing or damaged, nothing is judged. The published tasks of Stages 23, 24 and 28
  are read to count how many critical cases they hold.
- **Out:** six files in `exports/stage-29/`, with a schema each and a manifest with checksums.

Stage 22 reads this verdict, and this stage reads Stage 22's builds. That works because the builds do not depend on the verdict. `python -m meridian demo` plays Stage 22 with the
published verdicts and then makes them again. A second round gives the same files (`test_both_stages_reach_the_same_files_again`).

## What would change in production

| Today | In production |
|---|---|
| Made-up answers | answers from the real model, recorded with their time and cost |
| One author | a team that does not report to the builders, and an outside reviewer |
| A public demo key | a key in a key store, and a real signature |
| One SQLite file | a database with access rights for each role |
| Pick a person from a menu | company sign-in |
| Equal and near-equal text | also a search by meaning, checked by a person |
