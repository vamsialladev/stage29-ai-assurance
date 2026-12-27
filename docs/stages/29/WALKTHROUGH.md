# Offline walkthrough

The bank is fictional, the data is synthetic and the assistant's answers are made up. Everything runs on your computer with Python 3.11 or newer. It needs no internet, account
or key.

You will freeze a rule, find out that a test set is spoiled, build a clean one, and refuse a version that is cheaper and better on average. Allow about ten minutes.

## Start

From the repository folder. The first command rebuilds what the earlier stages published, and stops before the rule is frozen.

```powershell
python -m meridian demo --fresh
```

```powershell
python -m meridian serve
```

When a step names a person, open http://localhost:8023/assurance, pick them under **Viewing as** and press **Switch**. Then open the address in the step. The first time, the
page says **You cannot open this**, because only the group office may. The menu is there all the same. After each button, press **Show the updated page**.

## 1. Freeze the rule (1 minute)

As **Group engineering lead**, open http://localhost:8023/assurance/case/CASE-290001. There is no button to score anything. As **Group model risk officer**, open
http://localhost:8023/assurance/review, read the five lines of the rule and press **Freeze**.

## 2. Score today's version (1 minute)

As **Group engineering lead**, open http://localhost:8023/assurance/case/CASE-290001 and press **Score**. Version 1.1.0 gets 97 of 100. The last column says that the run does not count yet:
nobody has checked the set.

## 3. Find the spoiled cases (2 minutes)

As **Group audit lead**, open http://localhost:8023/assurance/runs and press **Check for overlap**. Seven cases are listed: four were also used in development and three are repeats. The run is
marked invalid, and its report is still there. Press **Rebuild the set**. Then press **Check for overlap** for `sealed-set-2.0`. Nothing is found.

## 4. Score the cheaper version (1 minute)

As **Group engineering lead**, open http://localhost:8023/assurance/case/CASE-290002 and press **Score**. Version 1.2.0 gets 98 of 100, and 8 of 10 critical cases.

## 5. Recommend it, and try to authorize it (1 minute)

On the same page, choose **Allow it**, write why and press **Recommend**. The page now says that somebody else must decide. You get no button, and the server refuses the request as well
(`test_engineering_and_authorization_are_different_identities`).

## 6. Try to go around the rule, then refuse (2 minutes)

As **Group model risk officer**, open the same case. Write what you checked and press **Allow**. The answer is that the rule refuses this version: 8 of 10, and 95% is needed. Give a reason and
press **Refuse**.

## 7. Appeal in two languages (1 minute)

As **Payments operations manager**, open the case and follow **Ask a person to look again**. Write a sentence and press **Send appeal**. The link at the top switches to Spanish. As **AI governance
committee**, open the case and answer. The verdict stays as it is.

## 8. Take a permission back (1 minute)

Still as **AI governance committee**, open http://localhost:8023/assurance/access. Find **Group engineering lead: score a version**, give a reason and press **Take it back**. The page of
`CASE-290001` no longer shows the engineering lead a button to score.

## 9. Look around

**Scorecard** shows every group with its interval. **Labels** shows where two made-up readers disagreed. For the finished story, run the full demo under Reset.

![Answer page after the full demo: version 1.2.0 is refused, with 98 of 100 on all cases and 8 of 10 on the critical ones.](screenshots/answer.png)

## Reset

Press Ctrl+C, then run `python -m meridian reset` and `python -m meridian demo`. That plays the whole story and gives the same files each time. For the stress cases (quality
regression, unsupported field, language disparity), run `python -m meridian scenarios`.

## If something goes wrong

| You see | Do this |
|---|---|
| "Stage 29 has already run on this database" | Run `python -m meridian demo --fresh` again |
| "There is no candidate to judge" | A file of Stage 22 is missing or damaged. Run `python -m meridian reset` and `python -m meridian demo` |
| "You cannot open this" | Switch to the person named in the step |
| The port is in use | Add `--port 8030` to `serve`, and use that number in the address |
