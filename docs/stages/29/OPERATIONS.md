# Operations

The bank is fictional and the data is synthetic. This runs on one computer. No service level is promised to anyone.

## Targets and measurements

The targets are proposals for a pilot.

| Objective | Target | Measured |
|---|---|---|
| Versions allowed below a floor | 0 | 0 of 2 in the demo run (synthetic · measured, [story.json](../../../reports/stage-29/story.json)) |
| Steps that must be refused, tried in the run | all refused | 6 of 6 (synthetic · measured, EV-290007 in [evidence.json](../../../exports/stage-29/evidence.json)) |
| Planted overlaps found | all | 7 of 7 (synthetic · measured, [story.json](../../../reports/stage-29/story.json)) |
| Time from a recommendation to a verdict | not set | not measured yet |
| Speed of the assistant | not set | not measured yet. No model was run |

## What to watch

Nothing alerts anyone today, and nothing runs on a schedule. The limits are proposals.

| Signal | Where | Act when |
|---|---|---|
| Verdicts that no longer stand | the page of each version | it says "Stands today: no" for a version in use |
| End of a verdict | the same page | it ends within 30 days. Both end on 2027-07-05 |
| Overlap in a new set | **Test sets** page | any case is listed |
| Open appeals | **Review** page | one waits longer than 5 working days |
| Permissions | **Permissions** page | somebody changed teams |
| Refused attempts | table `s29_refusals`. No page shows it yet | the same person comes back |

## When something fails

| What happens | What the app does | Test |
|---|---|---|
| Stage 22's file is missing or damaged | nothing is judged, and there is no verdict | `test_no_candidate_file_means_no_run` |
| There are no answers for a version | no score. The gap is on record | `test_no_candidate_means_no_verdict_and_the_gap_is_on_record` |
| One answer is missing | the whole score stops | `test_a_missing_answer_stops_the_score` |
| Test cases overlap | the run is invalid. The report stays | `test_overlap_invalidates_rebuilds_and_preserves_original` |
| The rule changes after it was frozen | no score until a new version is frozen | `test_rule_frozen_before_final_run` |
| The build, the final set, the frozen rule or the scoring code changes | the old verdict stops counting in the app. Stage 22 sees it only after the next export | `test_data_policy_code_or_model_change_expires_the_result` |
| A permission is taken back in the middle of a step | nothing is stored | `test_permission_taken_between_the_first_look_and_the_write` |
| The same request is sent twice | one effect | `test_the_same_request_twice_has_one_effect` |
| The verdict file is changed by hand | Stage 22 blocks every release, also if the checksum was corrected. Somebody who makes a new integrity code with the public key gets through | `test_a_broken_stage29_file_blocks_and_is_not_replaced`, `test_a_verdict_with_a_wrong_integrity_code_blocks` |
| The overlap check runs while somebody scores | the score is not stored | `test_a_check_during_the_run_stops_the_run` |

## Take back a verdict

1. The model risk officer opens the version and refuses it, with a reason. The last verdict counts.
2. **Stage 22 does not see this by itself.** No command writes only the export, and no alarm goes off. `python -m meridian demo` starts from the beginning, so it would undo step 1.
3. In Stage 22, report a critical incident on the version's page. That stops it. Stage 22 is a project of its own, and its pages are not in this repository. A real system needs an export after every verdict.

## Bring a refused version back

1. Write a new sealed set with at least 73 critical cases. Nobody on the team may see it.
2. Check it for overlap.
3. Freeze the rule for this review, before the first score.
4. Score once. Then somebody recommends, and somebody else decides. With fewer than 73 critical cases, or one failure among them, the app refuses to allow it
   (`test_a_refused_version_comes_back_only_with_73_critical_cases`).
5. **Score the version in use on the new set too.** Its old verdict stops counting as soon as the new set is added.

## Back up, restore and roll back

- **Demo data** needs no backup. `python -m meridian demo` rebuilds it.
- **Restoring a copy of the database** was not tested for this stage.
- **The software:** go back to the commit before. Stage 22 then uses its stand-in verdicts.
