# Review package

What to inspect, and what is not proven. The bank is fictional, all data is synthetic and all roles are simulated.

**Independent review: pending.** One author wrote the assistant's answers, the test cases, the rule and the review. The owner approved the plan on 2026-12-25. The
[three recommendations](ASSURANCE_DECISION.md) and the choices D-97 to D-105 were drafted by an AI coding assistant and approved by Vamsi on 2026-12-27.

| Area | What to read | What backs it up | Not proven |
|---|---|---|---|
| Decision | [Assurance decision](ASSURANCE_DECISION.md) | `test_aggregate_98_with_failed_critical_subgroup_blocks`, `test_the_cost_is_not_an_input_of_the_rule` | that 95% is the right floor. It is made up |
| Counting | [scorecard.json](../../../reports/stage-29/scorecard.json) | `test_the_published_intervals`, `test_73_cases_without_a_failure_clear_95_percent`, `test_floor_at_the_figure` | the accuracy of any model. The answers are made up |
| Test cases | [Dataset card](DATASET_CARD.md) | `test_overlap_finds_the_seven_planted_faults_and_nothing_else`, `test_the_same_case_in_other_words_is_missed` | that the cases look like real disputes |
| Separate people | [D-101](../../DECISIONS.md#stage-29-assurance) | `test_engineering_and_authorization_are_different_identities`, `test_revoked_permission_blocks_action` | that real people would disagree with their team |
| Labels | [Disagreement log](../../../reports/stage-29/disagreement_log.csv) | `test_agreement_and_disagreement_log` | anything about real annotators. Both are synthetic |
| Verdict file | [Schema](../../../contracts/stage-29-release-verdicts.schema.json) | `test_verdict_feeds_stage22_gate`, `test_signed_reference_detects_tampering` | who signed. The key is public |
| Invalid run | [Incident timeline](INCIDENT_TIMELINE.md) | `test_overlap_invalidates_rebuilds_and_preserves_original` | that a real team would notice as fast |
| Pages | [Walkthrough](WALKTHROUGH.md) | `test_from_an_unfrozen_rule_to_a_refusal`, `test_keyboard_language_and_escalation`, `test_assurance_pages_pass_axe` | screen-reader use, and browsers other than Chromium. No native speaker has read the Spanish texts |

Scenarios: 3 of 3 (synthetic · measured, [scenarios_observed.json](../../../reports/stage-29/scenarios_observed.json)). The same author wrote the rules, the cases and the expected answers.

## Differences from the approved plan

| Planned | Built |
|---|---|
| A page for incidents | no page. The incident is on the **Test sets** page, in the history of the version and in the [timeline](INCIDENT_TIMELINE.md) |
| Cases from Stages 23, 24 and 28 in the test set | they are only counted. All 100 cases were made here |
| 73 critical cases before a new version is allowed | the app checks it, as a condition beside the frozen rule and not inside it |
| A changed verdict reaches Stage 22 | only with a full rebuild. There is no command for the export alone |

## What a fresh reader found

A second AI agent reviewed the first build and reported 14 findings, two of them serious. That is not a review by an independent person. The two: a version could be allowed on a
spoiled set if two workers overlapped, and the team could block the overlap check with a chosen request key. Both are fixed and have a test
(`test_a_check_during_the_run_stops_the_run`, `test_a_caller_cannot_use_the_apps_own_keys`). The other findings were fixed or are written down as limits.

## For a human reviewer

1. Follow the [walkthrough](WALKTHROUGH.md) and try to authorize a version that you scored yourself.
2. Read ten cases in [final_set.json](../../../reports/stage-29/final_set.json) and answer them before you look at the key.
3. Read [DEC-290002](ASSURANCE_DECISION.md). Would you allow a version on ten critical cases?
4. Look for two cases that say the same in other words. The check cannot find them.
