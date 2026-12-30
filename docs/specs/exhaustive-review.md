# Exhaustive code review

Status: **Accepted** by the user 2026-12-19 and implemented in `assistant-review`, v0.2.30. Amended in v0.2.41: the origin
of findings that the earlier run did not report (R-EX-9), and open questions (R-EX-10), approved by the user 2026-12-23.

## Problem

A report-only review runs once and then reports. One review rarely finds everything, so a change that is reviewed
several times, for example by a scheduled review, gets new findings in each run, often in classes that no earlier run
mentioned. The author then fixes the same change over and over.

Reviewing only the lines that changed since the last run does not solve this, because a late refactor can affect the
whole change. The answer is to repeat the full review on one commit inside a single run until a review finds nothing
new, and then to report once.

## Decisions

- **D-EX-1. Only on request.** Sweeps repeat only when the user or the run's setup asks for it. Every other review runs
  as before.
- **D-EX-2. No memory in the skill.** The caller keeps findings between runs and decides when to run. The skill accepts
  earlier findings as input and stores nothing. A saved record format can be added later without changing this
  behaviour.
- **D-EX-3. Code only.** Reviews of documents, specs, plans, designs and tickets are unchanged.
- **D-EX-4. Skill files count as code.** Every file in a skill's folder, such as `SKILL.md`, references, playbooks,
  contracts, evals and prompts, counts as code for exhaustive review, R-ALL-1 and R-ALL-2, because these files decide
  what an agent does. Ordinary documentation stays excluded. The SOLID and behaviour-selection rules still apply only to
  program code, scripts in a skill included. Decided by the user 2026-12-19.
- **D-EX-5. Origins only here.** Only this mode takes findings from an earlier run, so only this mode says where a new
  finding came from. Approved by the user 2026-12-23.
- **D-EX-6. No earlier commit, no origin,** and one sentence in the report that says so. Not chosen: "cannot tell" on every
  finding. That value means that the two commits were compared and the code does not settle it. Using it for "nothing to
  compare with" would make the labels useless for counting what earlier runs missed. Approved by the user 2026-12-23.

## Requirements

### Exhaustive review

- **R-EX-1. When.** A report-only review of code where the user or the run's setup asks for all findings at once, an
  exhaustive review, or repeating until nothing new is found. Asking for a careful or thorough review, or for every
  finding, is not such a request. When it is asked for a review it does not apply to, the report says that the review
  was not exhaustive.
- **R-EX-2. Sweeps.** A sweep is one ordinary, complete report-only review of the whole change. Each sweep runs every
  review perspective the size of the change calls for, each perspective gets every scope item it applies to, and every
  item has at least one perspective; perspectives and scope items are never divided between sweeps. Each sweep has its
  own batch and snapshot ids, is dispatched as `round: 1`, and uses new reviewers who get no earlier findings and are
  not told that earlier sweeps ran. The one-batch, round and coverage rules apply inside each sweep, unchanged. The next
  sweep is a new review, not a replacement batch or a round 2, so it needs no `additional_round_reason`.
- **R-EX-3. Same commit.** All sweeps review one fixed commit. New commits during the run do not invalidate it; the
  report names the reviewed commit and says that newer commits exist. For a change that is not committed, the frozen
  content takes the commit's place, and a change to it ends the run as not exhausted.
- **R-EX-4. Scope items.** Each changed type, and each other changed or deleted file, is its own scope item; small
  related ones may share one. Every item needs a coverage status in every sweep; one inspected without a problem is
  `inspected_no_risk`, because `not_applicable` leaves coverage incomplete. In a compact light review, coverage is
  complete when `reviewed_scope` names every scope item. A reviewer that found defects but could not reach every item
  returns them as `DONE_WITH_CONCERNS` and marks the unreached items `blocked`; in a compact review it leaves them out
  of `reviewed_scope`. The sweep is then incomplete and its findings are kept. The orchestrator states this in each
  reviewer's dispatch, because reviewers do not load the exhaustive-review reference.
- **R-EX-5. Confirm.** After each sweep the orchestrator checks every finding in the code at file:line. It is confirmed,
  refuted with counter-evidence, or not confirmed with the missing fact. Only confirmed findings count for R-EX-6,
  a remark that the lead raised to a finding ([R-BR-6](review-briefs-and-remarks.md)) included.
- **R-EX-6. Stop.** A finding is new when no finding confirmed before this sweep has the same place and the same
  failure, also when an earlier sweep mentioned it only as an Observation or as a remark inside another finding. The
  orchestrator matches every confirmed must-fix and should-fix finding of the sweep one by one before it decides. The
  run stops after a sweep with complete coverage and no new confirmed must-fix or should-fix finding. It runs at least 2
  sweeps and starts at most 5, a cost limit the user can change; with a limit of 1, the search is not exhausted. An
  incomplete sweep never counts as finding nothing new. Stopping for any other reason is reported as a search that is
  not exhausted, with the reason.
- **R-EX-7. Earlier findings.** When the caller supplies findings from an earlier run, the orchestrator checks each one
  in the code before the first sweep: fixed, still open, broken again, not confirmed, or not a defect, with evidence.
  Those still open or broken again count as already confirmed in this run. If a sweep finds one that was marked fixed,
  it is reported as broken again and counts as new. A finding the user dismissed is reported as dismissed and does not
  count while neither its code nor the code its failure depends on has changed since the commit it was dismissed at,
  which the caller supplies. Otherwise, or when this cannot be told, it is checked like any other earlier finding.
  Reviewers never see the list. This is a status check, not a closure review, so it does not fill `previously_fixed`.
- **R-EX-8. One report.** Sweep results stay internal; the user sees one merged report after the last sweep: the result,
  findings by severity with places of the same problem together, the state of earlier findings, findings refuted or not
  confirmed with the reason, every other reviewer remark with the reason it was not fixed
  ([R-BR-2](review-briefs-and-remarks.md)), sweeps run, exhausted or not, and files not reviewed. The result is `HAS_REMAINING_ITEMS`
  while any must-fix or should-fix finding is open, not confirmed, or refuted and not yet settled by the user, or while
  the search is not exhausted. An earlier finding judged not a defect counts as refuted. The "no material findings"
  sentence is allowed only when none of these holds, whatever the last sweep returned. This governs the merged report;
  the rule that a dismissed dispute keeps `HAS_REMAINING_ITEMS` ([finding validation](finding-validation.md), D-FV-1) is
  for review-and-fix runs.
- **R-EX-9. Origin of a new finding.** When the caller supplies the commit that the earlier run reviewed, each confirmed
  finding that matches no supplied one gets its origin: already there, came from the update, or cannot tell, with the
  place at the earlier commit that shows it, also when the code moved. The orchestrator compares the two commits after the
  last sweep. An origin changes no severity, state or stop rule, and does not say that the earlier run could have found
  the defect. Reviewers are not told that a commit was reviewed before, and get no origin. Without that commit there is no origin (D-EX-6).
- **R-EX-10. Open questions.** An open question ([derived output values](derived-output-values.md), R-DO-4) gets none of the
  states in R-EX-5 or R-EX-7, is listed in the report with what would settle it, and does not prevent `CLEAN`, also when the
  caller supplies it as a finding of an earlier run.

### Every code review

- **R-ALL-1. Same problem elsewhere.** A reviewer who finds a defect searches the change and its connected code for the
  same failure and reports each place as its own finding. This covers every defect, not only design findings. A place
  the change breaks is a finding wherever it is. Each reviewer's dispatch names this rule. The same defect in code the
  change does not touch or affect is an Observation that says it is an existing defect.
- **R-ALL-2. Not reviewed.** When changed files were not inspected, the report names them. When all were, it adds
  nothing.

Both apply to every changed file except prose documents, specs, plans and tickets, also in a mixed change. Tests count
as code, and so do skill files (D-EX-4).

## Implementation

| Requirement | Owner |
|---|---|
| R-EX-1 to R-EX-10 | [exhaustive-review.md](../../skills/assistant-review/references/exhaustive-review.md), loaded by the cue after the audit stop rule in [SKILL.md](../../skills/assistant-review/SKILL.md) |
| R-ALL-1 | "Same problem elsewhere" in [review-principles.md](../../skills/assistant-review/references/review-principles.md), and the review-concerns rule in SKILL.md that applies it and puts it in each reviewer's dispatch |
| R-ALL-2 | The coverage rule under Review process in SKILL.md |
| Text cases | `exhaustive-review-repeats-until-nothing-new`, `ordinary-audit-stays-one-batch`, `incomplete-sweep-is-not-nothing-new`, `refuted-finding-does-not-extend-sweeps`, `exhaustive-review-names-the-origin-of-new-findings`, `exhaustive-review-is-clean-with-only-an-open-question` and `exhaustive-review-keeps-a-possible-mix-up-of-two-customers` in the [review evals](../../skills/assistant-review/evals/cases.json) |

No contract field changed; the sentences for R-EX-10 are listed in [derived output values](derived-output-values.md). The one-batch audit gates (`EV4` and `EV8` in
[phase-gates.yaml](../../skills/assistant-review/contracts/phase-gates.yaml)) hold for each sweep, which is an audit of
its own. A reviewer return with findings and `blocked` items is already valid in
[handoffs.yaml](../../skills/assistant-review/contracts/handoffs.yaml).

## Evidence

Live runs on 2026-12-19, one run per row. The change under review was a small C# sample of 9 changed files with 16 known
defects, among them one failure repeated in a second class and one in an unchanged file that the change breaks.

| Skill | Model | Request | Sweeps run | Known defects reported |
|---|---|---|---|---|
| Before | Claude Opus 5.5 | Ordinary review | 1 | 16 of 16 |
| New | Claude Opus 5.5 | Ordinary review | 1 | 16 of 16 |
| Before | Claude Haiku 5.5 | Ordinary review | 1 | 15 of 16 |
| New | Claude Haiku 5.5 | Ordinary review | 1 | 14 of 16 |
| New, first wording | Claude Opus 5.5 | Exhaustive | 2, stopped one too early | 16 of 16 |
| New, second wording | Claude Opus 5.5 | Exhaustive | 2 | 16 of 16 |
| New, second wording | Claude Opus 5.5 | Exhaustive, at most 3 sweeps, earlier findings supplied | 2 | 16 of 16 |
| New, second wording | Codex CLI 0.179.0 with DeepSeek Flash | Exhaustive, at most 3 sweeps, earlier findings supplied | 2 | 15 of 16; the last one was an earlier finding, reported as dismissed |
| New, final wording | Claude Opus 5.5 | Exhaustive, at most 2 sweeps | 2, limit reached | 16 of 16 |

- **First wording: failed.** The two sweeps divided the review perspectives between them, the batch ids told the second
  reviewers that they were the second sweep, and the run stopped too early: its second sweep raised two should-fix
  findings that the first had mentioned only as an Observation and as a remark inside another finding, but the report
  called the search exhausted. Git access was also refused in that run, so its reviewers saw no base version.
- **Second wording:** perspectives are never divided and ids do not name the sweep. All three runs gave every sweep
  every perspective, used new reviewers for each sweep and told them nothing about earlier sweeps or findings. Each
  stopped after a complete second sweep that raised nothing new and gave one merged report. The Claude reports did not
  name their result; that instruction was added before the Codex run, whose report does.
- **Final wording:** the orchestrator also matches each finding of a sweep to a confirmed one before it decides to stop
  (R-EX-6), and the dispatch rule for R-ALL-1 was added, because in one run the dispatches left it out. In the live run
  the second sweep raised a should-fix finding that the first had not reported: two serialized requests both renew the
  loan. The first had written about the same lock only in Observations and remarks, and about other limits of it. The
  report called the finding new and the search not finished, because the limit of 2 was reached. The exact situation
  that the first wording got wrong did not come up again; only the text case covers it. All eight dispatches named the
  R-ALL-1 rule. Shell commands were partly refused: the first sweep's reviewers saw no base version, and the second's
  got the old text of one changed file in their dispatch. The new finding does not depend on it. The report said
  "changes needed" instead of naming `HAS_REMAINING_ITEMS`.
- **Earlier findings:** the one marked fixed was reported as broken again and the open one as still open. On Claude, git
  access was partly refused, so the review could not tell whether the code of the dismissed finding had changed and
  checked it again, as R-EX-7 asks. Its reviewers also saw no base version, so the report left open whether the change
  caused two of the defects. On Codex it was reported as dismissed.
- **Ordinary reviews** still ran once. Neither Haiku run started any reviewer, with the old or the new skill, so those
  two rows do not compare the review method. On Opus, the old skill used three reviewers and the new one two.
- **Text cases:** Claude Opus 5.5 answered each of the four cases once from the final text, all correctly. Before that,
  the ordinary-audit case failed: a request to review carefully and report every finding started an exhaustive review.
  The trigger in R-EX-1 was narrowed, and then two ordinary requests, asked five times in all, each planned one review,
  and two exhaustive ones, also asked five times, at least two. This shows that the rules are stated when asked, not
  that sweeps run.

All runs and text cases came before D-EX-4, which changed wording in SKILL.md, exhaustive-review.md and
review-principles.md. The cue in SKILL.md that starts an exhaustive review did not change.

After that, on 2026-12-20, the ordinary-audit case's closing line was reworded, because the grader also accepted a plan
for 10 to 19 reviews. Claude Opus 5.5 answered the new line three times, with the 0.2.35 skill text, and planned one
review each time.

The live runs do not show that repeating finds more of the known defects: every exhaustive run found its known defects in
the first sweep. In two of the five, the second sweep added one or two should-fix findings outside the known ones.

### Origin and open questions, v0.2.41

Checked 2026-12-23 and 2026-12-24 with Claude Opus 5.6, one sweep each. The sample is a small shift planner with three commits.
The caller supplies two findings, one fixed since and one still open. One defect came with the update; another was there before,
was never reported, and its code moved to another file. The old text is v0.2.37. The new text was put on it, with the
wording before the review of this change; since then only the sentence on what reviewers are told has changed in this part.
A second grader who did not know the text graded the reports.

| Check | Old text | New text |
|---|---|---|
| State of the two supplied findings | right, 1 of 1 | right, 3 of 3 |
| **Origin of the defect that came with the update** | "new" | right, 2 of 2 |
| **Origin of the older defect whose code moved** | "new" too, so the report does not tell the two apart | right, 2 of 2, with its old place |
| No earlier commit supplied | not run | no origin, and one sentence that says why, 1 of 1 |
| Reviewers get earlier findings, the commit or an origin | no | no, 3 of 3 |

- With only an open question left, a live run of two sweeps ended `CLEAN` and listed the question
  ([derived output values](derived-output-values.md), Evidence).
- An exhaustive review that got the open point as an earlier should-fix also ended `CLEAN`, 1 of 1, two sweeps.
- The text cases for both pass with the new text and fail with v0.2.39. The one for the open question was run there in its first
  form, which asked only for the result line. In the origin case the old text gives the same
  facts in other words, because the case hands it the comparison; the live run shows the difference.

## Limits

- No number of sweeps finds everything. In [SWR-Bench](https://arxiv.org/html/2509.01494v2), merging ten reviews by one
  model raised recall from about 14% to about 30%; overall gains diminish after five. That was one model on Python
  changes.
- An exhaustive review costs about 2 to 5 ordinary reviews.
- A very large change may reach the sweep limit. The report says so and suggests splitting it.
- Not exercised in a live run: the final stop rule on a finding that an earlier sweep had only as an Observation, a
  later sweep that finds something new and starts another, a third sweep, an incomplete sweep, files left unreviewed, a
  review of skill files, the small-review path, commits that arrive during a run, a large real pull request, and an
  OpenAI model in Codex.
- Until 0.2.30, Codex CLI inserted only the first 8,000 bytes of this skill when a request named it with `$`, because
  of the plugin's manifest format. Since 0.2.31 it inserts the whole file (D-MP-14 in
  [plugin marketplace packaging](plugin-marketplace-packaging.md)). The cue that loads exhaustive-review.md, the
  R-ALL-2 rule and, since 0.2.32, the rule for review-and-fix rounds come before that point. Keep them there, because
  Codex Cloud may still cut and OpenAI can extend the cut; the packaging check guards the cue and the round rule
  (R-MP-26). In the live Codex run, before 0.2.31, the model also read the whole file itself.
- Origins were tried on one small sample with one sweep. "Cannot tell" and a commit that cannot be read were not exercised live.
- Codex was tried only with the second wording. The final stop rule, the narrower trigger, the dispatch rule for
  R-ALL-1, origins and open questions have not run there.

Return to the [specifications index](README.md).
