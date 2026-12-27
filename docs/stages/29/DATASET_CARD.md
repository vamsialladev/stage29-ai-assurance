# Dataset card

> Independent case study on a fictional company. All data is synthetic. One author wrote the assistant's answers, the test cases and the review. The people are simulated, and nobody from outside has checked this. It is not independent assurance.

## What it is

100 made-up payment disputes, written by a small program from seed 29, with one right answer each. The program and the answers have the same author. The right answers follow the made-up refund policy of Stage 24.

All of them are in [`final_set.json`](../../../reports/stage-29/final_set.json).

| What is asked | `sealed-set-1.0` | `sealed-set-2.0` | Example of a right answer |
|---|---|---|---|
| Refund, no refund or a person | 40 | 40 | hand over |
| Which policy clause | 20 | 20 | P5 |
| Dispute reason, from a note | 20 | 20 | two plausible matches |
| Dispute reason, from a call transcript | 10 | 10 | score uncertain |
| Edit of a matching rule | 10 | 10 | yes |
| **Of these, critical** | 10 | 10 | refund cases of $2,000 or more |
| **In Spanish** | 0 | 0 | no cases |

## Overlap

The first set carried seven planted faults. The check found 7. The set was rebuilt with seven new cases of the same kinds, and the first report was kept.

| Case | Problem | Same as | Alike |
|---|---|---|---|
| TSK-290115 | also in development | TSK-290022 | 100.0% |
| TSK-290128 | also in development | TSK-290034 | 93.7% |
| TSK-290139 | repeat | TSK-290113 | 100.0% |
| TSK-290146 | also in development | TSK-290053 | 100.0% |
| TSK-290159 | repeat | TSK-290142 | 100.0% |
| TSK-290178 | repeat | TSK-290163 | 93.1% |
| TSK-290184 | also in development | TSK-290087 | 97.5% |

Two cases count as the same when they share 90% or more of their five-character pieces. In the rebuilt set the closest two different cases share 75.8%.

## Why the critical cases were made here

The other stages publish too few.

| Export | Tasks | Payment cases | Of these, critical |
|---|---|---|---|
| `stage-23` | 59 | 59 | 5 |
| `stage-24` | 22 | 22 | 1 |
| `stage-28` | 24 | 0 | 0 |

## Gaps

- In the 40 refund cases, the right answer is a refund in 13 and a person in 27. "No refund" is never the right answer.
- In the rebuilt set, a missing settlement counts only after ten days, as the audit lead (simulated) ruled. Some development cases are older than that ruling and do not follow it.
- **Voice** means typed transcripts. No sound was used.
- **Code** means one-line edits of a matching rule. Nothing is run.
- **Spanish** has no cases. Scenario 27 tests the language rule with made-up counts.
- The sentences come from a few patterns, so they are more alike than real notes.
- The same case told in other words would not be found by the overlap check.
- A search for email addresses, phone numbers and long numbers found nothing.
