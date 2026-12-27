# Incident timeline: the first test set was spoiled

> Independent case study on a fictional company. All data is synthetic. One author wrote the assistant's answers, the test cases and the review. The people are simulated, and nobody from outside has checked this. It is not independent assurance.

**What happened:** 7 of 100 test cases overlapped. 4 cases are also in development and 3 are repeats. One result rested on them. No version had been allowed on it.

## Timeline (simulated)

| Time | Step | What |
|---|---|---|
| 09:03 | First run | version 1.1.0 scored 97 of 100 on sealed-set-1.0 |
| 09:04 | Found | the overlap check found 7 faulty cases |
| 09:05 | Taken back | the run was marked invalid, and its report was kept |
| 09:05 | Fixed | sealed-set-2.0 was built with new cases |
| 09:05 | Checked | no overlap in the new set |
| 09:05 | Tested again | version 1.1.0 scored 96 of 100 |
| 09:07 | Verdict | version 1.1.0 was allowed |

## Impact

| Who | Impact |
|---|---|
| Customers | none. Nothing was released on the first result |
| The team | one result lost, and one more run |
| Earlier verdicts | none existed |

## The message we would send (prepared, not sent)

> To the engineering lead and the payments operations manager. The first test of version 1.1.0 does not count. 7 of its 100 cases overlapped, so the result could look better than it is. We kept the report, replaced those cases and tested again. No customer is affected. Questions go to the group audit lead.

## What we changed

A verdict now needs an overlap check that found nothing. The app refuses one without it (`test_a_verdict_needs_a_checked_set`), also when two people work at the same moment (`test_a_check_during_the_run_stops_the_run`).
