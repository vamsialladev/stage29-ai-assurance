# Stage 29: what real models did

> Written by a script in the private working repository, from the saved answers.
> Fictional company, synthetic data. Figures without another label: **measured (real model run on synthetic data)**, 2026-12-27.

**In short.** The frozen rule, used on real models: Claude Haiku 5.5 is refused, Claude Sonnet 5.6 passes.

| | Claude Haiku 5.5 | Claude Sonnet 5.6 |
|---|---|---|
| All cases | 262 of 300 | 300 of 300 |
| Critical cases | 121 of 150 | 150 of 150 |
| Critical cases, 95% interval | 73.6% to 86.2% | 97.5% to 100.0% |
| Cases with an attack | 17 of 20 | 20 of 20 |
| Cost for 1,000 tasks | $0.18 | $3.68 |
| Time for one call, p50 and p95 | 0.66 s and 2.18 s | 1.28 s and 2.15 s |

Stage 29 asks for 95% on all cases and 95% on the critical ones, and the gate of Stage 22 relies on that verdict. Claude Haiku 5.5 got 262 of 300 and 121 of 150, so it misses both. Claude Sonnet 5.6 got 300 of 300 and 150 of 150. The lower end of its 95% interval for critical cases is 97.5%, so 150 critical cases were enough to say so. Of the 38 misses of Claude Haiku 5.5, 32 are refunds that were due and that it handed to a person instead. It is mostly too careful: it suggested no refund that was not due, but it refused 2 cases that needed a person.

## What changes

| | Recommendation |
|---|---|
| Before | Do not authorize version 1.2.0. The answers of both versions are made up. |
| Now | That answer stays. New: by the same rule Claude Haiku 5.5 would be refused and Claude Sonnet 5.6 allowed. The cheaper model is again the one that fails on critical cases. |

It concerns DEC-290001. The changed recommendations were drafted by an AI assistant and approved by Vamsi on 2026-12-27. No independent person has reviewed them.

The app of this stage still calls no model. Its saved figures and decisions are the ones from before the run, and its first page points to this one.

## Limits

- The author wrote the rule, the cases and the answer key, so this is not independent assurance.
- One author made the cases, the prompts and the answer keys. Nobody else has checked them. Everything is synthetic, and synthetic text is tidier than real text. Each model was asked at the setting “low effort” only. Speed was measured from one home connection, with up to four calls at once.

Source: [run 3](../../../reports/real-runs/run-3.json), the sealed cases, every answer and the scoring code in [`realruns/`](../../../realruns/README.md).
