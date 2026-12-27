# Decisions

How this repository was built, and why. The simulated business decisions are separate records, in `exports/stage-29/decisions.json`.

An AI coding assistant (Claude Code) drafted these. The owner approved D-01 to D-06, D-19 and D-23 on 2026-12-21, and decided D-75 on 2026-12-25. No review of
D-56 to D-60 is on record. The part about this stage says what the owner has reviewed there. Numbers follow the private working repository, so there are gaps. The missing ones are about other stages.

## Core

**D-01. Standard library only, one process, one SQLite file.** The app has no runtime dependencies. A reader can run it
offline with Python alone. The cost is a hand-written router and HTML templates. Revisit if a second service or more
than one writer is needed.

**D-02. State is the last event, never a separate field.** A restart recovers every case from the log. Database triggers
refuse edits and deletions on the append-only tables. The cost is that listing cases needs a join.

**D-03. Money is whole cents, rounded once, half away from zero.** Ratios stay exact until display. This keeps the two
$5,250 results equal instead of nearly equal.

**D-04. A simulated clock.** Nothing in the demo reads the real time, so two runs give identical files. Speed is the
exception. It is measured by `bench` and kept in its own report.

**D-05. Personas, not sign-in.** The app has a fixed list of identities to show who may do what, and each stage adds its own. This is not authentication, so
the server binds to this computer only and refuses any other host name.

**D-06. The manifest names the last commit that changed an input.** An export cannot contain the hash of the commit that
stores it. `code_dirty` says whether uncommitted changes were present.

**D-19. Notes are redacted before they are stored.** Email addresses, account numbers and phone numbers are removed first, so
they never reach the log or the exports. It works by pattern and can miss unusual formats.

**D-23. The snapshot is scanned before it is written.** Any finding blocks the whole export. The scan is pattern-based, so a
person should still read public files.

## Code that several stages share

**D-56. One list of stages.** The commands, server, snapshot and CI named Stages 23 and 24 one by one. Eight more stages would have edited the same lines, often
at the same time. A new stage now adds one entry to `meridian/stages/index.py` and its own files. We did not build a plugin system that finds stages
by itself: a list is easier to read, and the order matters, because each stage reads what earlier ones exported.

**D-57. The shared levers live in a child of the baseline.** A funding cut and a vendor price rise must change several stages under one scenario ID. The baseline
holds Ledgerline's assumptions and is never edited, so `SCN-FY27-GROUP` is its child. It must keep the baseline's seed, period, currency and boundary.

**D-75. Four statuses, and a note for made-up inputs.** A status is measured, projected, target or unverified. A planning input that somebody made up is
"unverified" with the note "assumption". It is not a fifth status. The publication scan lets "unverified" into a public file only with that note, in every file type.
Any other unverified figure still stops the snapshot. The owner decided this on 2026-12-25.

**D-58. One evidence ID holds one result.** `store` used to replace a record that had changed, which could turn an invalidated result back into a current
one. Now a new result needs a new ID. The demos rebuild from an empty database, so nothing else had to change.

**D-59. The group office is a tenant of its own.** Governance, assurance and the board belong to no division. Their people read published exports. The server
refuses them any division's case, like any other tenant.

## Stage 29, assurance

The owner approved the plan on 2026-12-25. An AI coding assistant (Claude Code) made the choices below while building. They and the three recommendations,
[DEC-290001 to DEC-290003](stages/29/ASSURANCE_DECISION.md), are **drafted by AI, pending Vamsi's review**.

**D-97. Ten critical cases are enough for rule 1.0, and 73 are needed to reopen.** *(Drafted by AI, pending Vamsi's review.)* The rule asks for 95% on at least ten critical cases, so version 1.1.0 is allowed with 10 of 10.
That does not prove 95%, and every verdict says so. A refused version, or a new one beside an allowed one, needs at least 73 critical cases and no failure. The app checks that. It is a setting beside the rule, so it is not frozen with it.

**D-98. A verdict may be stricter than the rule, never kinder.** *(Drafted by AI, pending Vamsi's review.)* The risk officer can refuse a version that meets every floor. Nobody can allow one that does not.

**D-99. An invalid run stays in the records.** *(Drafted by AI, pending Vamsi's review.)* The first test set holds seven planted overlaps. The run on it is kept, marked invalid and exported with that mark.

**D-100. Two cases count as the same at 90% shared pieces.** *(Drafted by AI, pending Vamsi's review.)* The planted ones share 93% or more, and the closest two different cases share 76%. The same case in other words is not found.

**D-101. Permissions belong to a person, not only to a role.** *(Drafted by AI, pending Vamsi's review.)* They are read at every step. An engineering role can never hold the permission to decide, and whoever prepared the test set cannot decide on it.

**D-102. The signature is an integrity check with a public key.** *(Drafted by AI, pending Vamsi's review.)* It shows a changed byte. It does not prove who signed, and no text here says that it does.

**D-103. Stages 22 and 29 read each other's files.** *(Drafted by AI, pending Vamsi's review.)* Stage 29 judges what Stage 22 submits, and Stage 22 reads the verdict. The verdict file holds no Git revision, so a second
round gives the same files. On an empty folder Stage 22 starts with its stand-in, and a test keeps the two equal.

**D-104. There is no Spanish test case.** *(Drafted by AI, pending Vamsi's review.)* The language rule is tested with made-up counts. Every verdict says that only English was tested.

**D-105. No AI model.** *(Drafted by AI, pending Vamsi's review.)* Scoring compares an answer with a key, and a person must be able to repeat it by hand ([why](stages/29/ARCHITECTURE.md#why-there-is-no-ai-model)).

## The real model run

**D-150. Real models are asked beside the apps, never inside them.** *(Drafted by AI, pending Vamsi's review.)* The runner has its own folder, needs a key and has caps. The apps call no model, and their saved results give the same files every time. So the exports stay as they were, and a note on six first pages points to the later result.

**D-154. Claude Sonnet 5.6 instead of the default where a wrong answer costs money (Stages 22, 23, 24, 27 and 29).** *(Drafted by AI, pending Vamsi's review.)* Claude Haiku 5.5 is the default because it is about 20 times cheaper. It missed both 95% floors in run 3, 121 of 150 critical cases against 150 of 150, and drafted 5 wrong refunds and 8 wrong declines in run 5. On payment tasks in run 1 its interval for critical ones starts under 95%. No model is released by this. Each one still goes through the gate of Stage 22.

## About this public copy

A script builds it from the private repository: this stage's files, one commit, and no history. This stage reads what earlier ones published, and its code uses some of
theirs. So the modules that are really imported are here too, unchanged except for one comment: Stage 23 (a payment ledger), Stage 24 (a dispute agent), Stage 28 (an operations desk) and Stage 22 (the release gate that submits the versions and reads the verdicts). Their pages, documents, reports and own tests are not. The saved results come
out the same to the byte. The real model run is here with its cases, its answers and its scoring. The code that called the models needs a key, and it stayed in the private repository. The cost: `code_revision` in the exports names a commit that a reader cannot look up.
