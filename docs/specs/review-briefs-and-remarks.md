# Review briefs and remarks

Status: **Accepted** by the user 2026-12-28 and implemented in `assistant-review` and `assistant-workflow`, v0.2.55. Amended in v0.2.56: how a remark is rated (R-BR-5, R-BR-6), approved by the user 2026-12-29.

## Decision summary

- **Decisions** (user, 2026-12-28):
  - A review brief leaves out the author's view, and every remark that was not fixed is reported.
  - A third rule, that reviewers try to break each changed rule and show the attempt, goes in only if a test shows that it finds clearly more. The test was not run: the owner's own reviews had already found all six serious problems with an older version of the same skill (see Evidence).
- **Decisions** (user, 2026-12-29):
  - A remark is rated by what goes wrong. "Rare", "the spec admits it" and "errs on the safe side" no longer lower a rating.
  - The lead checks each remark once before it leaves it unfixed.
  - Both are built after 8 of 12 planned trial runs, without reaching the planned pass mark, which needs all runs.
- **How sure**: high that the listed problems were missed and that remarks were dropped, read from the session logs. Medium that the author's view was the cause. The first two changes have not been run on a model. Medium that the rating rules hold outside the cases they were written for: the trial was small (see Evidence).

## Problem

Pull requests 207, 208 and 209 passed the review of the session that built them. The owner then reviewed them and reported 12 problems, 6 of them rated "should fix".

| | Reviews by the building session | The owner's reviews |
|---|---|---|
| Request | Briefs written by the session that made the change | A short request to review the pull requests, with nothing on what to check |
| `assistant-review` | Loaded for 207 and 209, not for 208 | Loaded, 0.2.49 or 0.2.50 |
| Serious problems found | 0 of 6 | 6 of 6 |

- **The author's view reached the reviewers.** The 207 brief asked whether each removed field was really unread. The problem was elsewhere: what the field reported was lost when a check also failed. The first 208 brief listed files to check for contradictions, without the file that contradicted the new rule. Later 209 briefs said that a pass is welcome.
- **Remarks were lost.** Reviewers saw three of the smaller problems and rated them low, optional or harmless. The session left them unfixed and told the owner about half of one. The compact reviewer return had no place for remarks.
- **Remarks were rated too low.** On pull request 211 the owner rated four problems "should fix". The reviewers had seen most of them and called them optional or harmless, and the session kept every rating. The severity definitions described program code, so a contradiction between two rules or a test that passes a wrong report matched none of them.

## Requirements

- **R-BR-1. A brief leaves out the author's view.** It gives the change, the original request, and the scope, evidence and checklists that the skill's rules require. It leaves out the author's conclusions, the author's own concerns or list of what to check, any hint of which verdict is welcome, and unfixed review points: remarks that were not fixed and decisions not to fix a finding, each with its reason. A concern that the user raised stays in. A limit that the user decided by name goes in too, in the user's words and named as the user's decision, also when they decided it in answer to a finding, but without that finding; the scope never limits where the reviewer may look, and a re-review still gets the list of fixed findings.
- **R-BR-2. No remark disappears.** Every reviewer remark that was not fixed is reported in one line with the reason, optional ones included. The compact return and the compact review records have a `remarks` field, an empty list when there are none, so that a forgotten remark does not look like none; a structured reviewer returns them in `observations`, and the full result lists them in `nits`. The lead carries the remarks of earlier rounds to the final report, because the reviewers of a later round do not see them. The task journal, the plan file and a session handover keep them between rounds and sweeps, so a compacted or resumed session still has them. Work with none of these relies on the session's own summary, and remarks of an earlier round that are gone are reported as unknown. The report then says that a decision not to fix a finding may be among them. This does not change the result by itself, but a recorded number that shows a lost decision not to fix a finding keeps the review not passed until the user settles it, in chat too. The settlement is written down with its date where the number stands, and nobody asks about it again; the result then follows the existing rule for a dispute that the user dismissed, so a structured review-fix still ends with remaining items. Reviews finished before 0.2.55 stay valid as recorded. Remarks do not block a pass, unless the lead raised one to a finding (R-BR-6), and the rule to confirm a finding before fixing it does not change. QA observations are not covered: QA is a separate step with its own result.
- **R-BR-3. The first two rules survive a cut.** They stand in `assistant-review`'s `SKILL.md` before byte 8,000, with the link to the brief rules, and the packaging check names all three. The same check now also names Workflow's stop on a blocking sentinel check in unattended runs, which a merge on the branch of pull request 209 had pushed past that point; the owner's review found it.
- **R-BR-4. Unfixed review points stay out of what reviewers read while a round is still to come.**
  - A plan file that is or will be committed is part of the reviewed change, so it names only the journal or notes file, Git-ignored or outside the repository, that holds them. They stay out of commit messages too.
  - In an unattended run, the pull request description and the reviewers' handoff leave them out, and no pointer in a handoff leads to a record that holds them. The description shows how many there are of each kind, updated after each round, and gets the points themselves after the last round or when the run stops. A run that finds numbers without the points looks in its own files, then in the edit history, and reports what is gone as lost and keeps it in the numbers, until a person settles it and it is named there as settled. A point whose detail may not be published keeps its line, which says that the detail is withheld and where an owner can read it. A lost decision not to fix a finding, known from its number, keeps the review not passed (R-BR-2).
  - The rules for the lead stand in `brief-rules.md`, which no reviewer loads: they name the places that hold the points. Reviewers load only the perspective briefs in `review-briefs.md`, and a contract check keeps it that way.
  - Accepted limits: a person's later reviewer can read the points in the description, because the person has to see them there. Without a pull request, a killed run leaves no trace of them, and a stopped run lists them in a run report, which is not edited afterwards, so a resumed run's reviewer can read them in the issue. A question about a finding that a run posts in the issue can be read there; the lead leaves it out of the brief, but a reviewer who opens the issue sees it. A run that stops because another run is active writes nothing more, so its points show only as numbers.

- **R-BR-5. A rating follows what goes wrong.** The reviewer roles hold the one severity definition. A situation that the change causes or affects is at least should-fix when the change breaks its own requirement, two rules give different answers, work is blocked (also again after it was settled), or a check passes a wrong result or fails a right one. How rare it is, on which side it errs, and that a spec lists it do not lower the rating. Evidence that it can't happen or changes nothing does, and so does a limit that the user decided by name, except for security and data loss. A situation that also fits must-fix is must-fix. When a file or document is reviewed as a whole, all of it counts as the change. Open questions, claims without the evidence the role asks for, defects the change neither touches nor affects, and severities set, or paths and topics left out, by a project's review rules keep their own rules, and so do the design points that the Reporting Rule in `review-principles.md` makes a nit or non-blocking. Reviewer agents that were installed separately keep the old definition until they are updated; the lead's check (R-BR-6) reads the definition that ships with the skill.
- **R-BR-6. The lead checks each remark once.** Before it leaves a remark unfixed, the lead puts remarks about the same place together and rates them by R-BR-5. One that is should-fix or higher, and that it confirms in the cited text, becomes a finding with its own ID. In a structured record it belongs to each pass that returned it with complete coverage of that place, has an ID in that pass's namespace and is no longer listed as a remark. When no such pass exists, the raised problem is a remaining item. A coverage gap always stays. If another batch replaces that one, it is kept and counted with the unfixed remarks until the lead has checked it there. In an exhaustive review it counts for the stop rule. One that does not hold stays a remark and is not a dispute for the user. The check never lowers a rating. The rule stands in `brief-rules.md`, which only the lead loads.

## Evidence

- The owner's reviews are one try per pull request. They differ from the others in the session, the brief and the skill version, and they could run the eval grader, so they do not prove which difference mattered.
- Not chosen: more reviewers (the [review benchmark](review-benchmark.md) showed no clear gain), and a trial session for every new rule (48 trial runs for 208 did not show its problems).
- The rating rules were tried on pull request 211 before the owner's fixes, with helper agents that got the checked facts (reviewer) or the reviewers' remarks (lead). Three real problems should be raised and five harmless points stay low:

  | Role | Wording | Runs | Real problems raised | Harmless points kept low |
  |---|---|---|---|---|
  | Reviewer | Old | 3 | 4 of 9 | 15 of 15 |
  | Reviewer | New | 1 | 3 of 3 | 5 of 5 |
  | Lead | Old | 3 | 0 of 9 | 15 of 15 |
  | Lead | New | 1 | 3 of 3 | 5 of 5 |

  The trial stopped at its usage limit. The wording was written with these cases in view, some sentences were added after it (the whole-file rule, the user's limit in the brief, how a raised remark is recorded), the session that ran the trial also scored it, and the runs test the rating, not whether a problem is found. Codex was not tried. The fourth problem, a remark about what reviewers are told, was never raised with either wording.
- Known limit, also before this change: a security or data-loss limit that the user accepted keeps its rating, so a structured review-fix that finds it again asks again.
- If the owner's reviews still find serious problems after this change, the next step is the test of the third rule.

## Verification

Eval cases `review-brief-leaves-out-the-authors-view` and `review-report-keeps-every-unfixed-remark` in the [review evals](../../skills/assistant-review/evals/cases.json), graded offline on written right and wrong replies, not tried on a model. The report case asks for one closing line per open remark, with its file and a reason, and fails when a line is missing, its reason is empty, or its reason is only one of a few listed words such as "none", "n/a" or "already fixed". Other ways to say nothing, or to call an open remark fixed, still pass. The line format names the reason, so the case does not show that a model gives reasons unasked, and the grader cannot tell a good reason from a bad one or check the prose above the lines. The brief case passes a brief that leaves notes out without saying why. Cases `review-rates-a-remark-by-what-goes-wrong`, `review-keeps-points-without-harm-low` and `lead-checks-each-remark-before-leaving-it` cover R-BR-5 and R-BR-6. They are graded the same way, on the closing lines only, so the reasons in the text above them are not checked. Case `raised-remark-is-recorded-as-a-finding` checks the structured record of a raised remark; its written right reply passes, and one with an ID outside the pass's namespace, a coverage entry left at `inspected_no_risk`, the finding on another coverage entry, or the point still listed as a remark fails. No case covers the exhaustive stop rule, a raised nit, a remark raised where coverage is incomplete, the exceptions for project rules and for security, or joining remarks about the same place. No case covers the unattended part of R-BR-4, because a written reply only shows what a run says it would do. The structure, containment, sync and contract checks cover the files.

Return to the [specifications index](README.md).
