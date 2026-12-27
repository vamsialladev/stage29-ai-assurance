# Assurance decision

> Independent case study on a fictional company. All data is synthetic. One author wrote the assistant's answers, the test cases and the review. The people are simulated, and nobody from outside has checked this. It is not independent assurance.

**Later:** real models were asked the same question on 2026-12-27, and that changed or added to the advice: [what they did](REAL_MODEL_RUN.md). This page shows the result from before that run.

**Status: Recommendation drafted by an AI assistant from a plan that the owner of this project approved on 2026-12-25. The wording is pending the owner's review. The simulated approvals inside the demo run are scripted. No independent person has reviewed it.**

## The two verdicts

|  | Version 1.1.0 | Version 1.2.0 | Floor |
|---|---|---|---|
| All cases | 96 of 100 (90.2% to 98.4%) | 98 of 100 (93.0% to 99.5%) | 95% |
| Critical cases | 10 of 10 (72.2% to 100.0%) | 8 of 10 (49.0% to 94.3%) | 95% |
| All other cases | 86 of 90 (89.1% to 98.3%) | 90 of 90 (95.9% to 100.0%) | none |
| Cost of an attempt | $0.40 | $0.24 | does not decide |
| Verdict | **allowed** | **refused** |  |
| Integrity code | `2024910ef5bc32e9` | `408429faddfb778e` |  |

In brackets: the 95% Wilson interval. The answers are made up and no model was run. Only the counting is real, so no figure here is the accuracy of a model. The integrity code shows a changed byte. It is not a qualified signature.

The saving is $16.00 on these 100 cases, or $192 a month at 1,200 attempts (projected). The 2 wrong refunds add up to $8,699.30, before a person catches them.

## DEC-290001: Should the bank authorize the cheaper version 1.2.0?

**Do not authorize version 1.2.0.** It is right on 98 of 100 cases, and today's version on 96 of 100. On the critical ones it is 8 of 10 against 10 of 10. It costs 40% less an attempt, which is $16.00 on these cases. The two wrong refunds add up to $8,699.30, before a person catches them. All of these figures are made up.

| Option | Decision | Why |
|---|---|---|
| Refuse it and keep 1.1.0 | Chosen | It got 2 of 10 large refunds wrong, and the floor is 95%. |
| Authorize it, because the average is better | Not chosen | 98 of 100 against 96 of 100 hides where the errors are. |
| Authorize it and let a person catch the errors | Not chosen | A person does approve every refund. Nobody has measured how many wrong ones a reviewer misses. |

- **Disagreement (simulated):** The engineering lead says that a person approves every refund, so the errors would be caught. The answer: that share was never measured.
- **For customers:** Customers with large disputes keep the version that got those cases right.
- **We go back if:** Not authorized, so there is nothing to roll back. To reopen: a new sealed set that nobody has scored; at least 73 critical cases; no critical failure; a rule that is frozen before the run.
- **Who:** recommended by the AI assistant that drafted it, to be decided by Model risk officer (simulated), run by Payments operations manager (simulated), appeals to AI governance committee (simulated)
- **Evidence:** EV-290001, EV-290002, EV-290003, EV-290004, EV-290005. Review on 2027-04-07. Ends 2027-07-05

## DEC-290002: May version 1.1.0 stay allowed on ten critical cases?

**Keep version 1.1.0 allowed until the review, and collect more critical cases.** 10 of 10 meets the floor as a count. The 95% interval still starts at 72.2%. It takes 73 cases without a failure before the interval clears 95%. The next version has to bring them.

| Option | Decision | Why |
|---|---|---|
| Allow it, with the limit written on the verdict | Chosen | It meets both floors of the frozen rule, and a person decides every dispute. |
| Stop it until 73 critical cases exist | Not chosen | The rule was frozen without that condition. Changing it after the result would be the wrong order. |
| Allow it and say nothing about the ten cases | Not chosen | 10 of 10 looks like proof, and it is not. |

- **Disagreement (simulated):** The audit lead would stop it now. The answer: that is a new rule, and it should be frozen before the next run, not after this one.
- **For customers:** Nothing changes. A person decides every dispute.
- **We go back if:** One critical failure in new cases, a change of the build, or the end date of the verdict.
- **Who:** recommended by the AI assistant that drafted it, to be decided by Model risk officer (simulated), run by Payments operations manager (simulated), appeals to AI governance committee (simulated)
- **Evidence:** EV-290001, EV-290002. Review on 2027-04-07. Ends 2027-07-05

## DEC-290003: What happens to a result when its test cases overlap?

**Invalidate, keep, rebuild and score again.** 7 of 100 cases overlapped: 4 with development and 3 were repeats. The report on them is unchanged and marked invalid. The new set has 0 overlaps.

| Option | Decision | Why |
|---|---|---|
| Mark it invalid, keep it, replace the faulty cases and score once more | Chosen | The mistake stays visible, and the new result rests on clean cases. |
| Leave the seven cases out and count the rest | Not chosen | The groups would change size after the result was known. |
| Delete the first report | Not chosen | Nobody could see that the check found something. |

- **Disagreement (simulated):** The engineering lead wanted to keep the first result, because seven cases change little. The answer: that is easy to say once you know the result.
- **For customers:** None. No version was allowed on the first result.
- **We go back if:** If the new set turns out to overlap as well, its verdicts stop counting in the same way.
- **Who:** recommended by the AI assistant that drafted it, to be decided by Model risk officer (simulated), run by Payments operations manager (simulated), appeals to AI governance committee (simulated)
- **Evidence:** EV-290006, EV-290007. Review on 2027-04-07. Ends 2027-07-05
