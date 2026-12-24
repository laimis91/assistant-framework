# Derived and overwritten output values

Status: **Implemented** in `assistant-review`, v0.2.37. Approved by the user 2026-12-23 on the condition that a test first
shows the current skill missing such a bug, which it did ([Evidence](#evidence)). Request:
[issue 185](https://github.com/laimis91/assistant-framework/issues/185). Amended in v0.2.41: how to rate a guarantee that
is only unproven (R-DO-4), approved by the user 2026-12-23.

## Decision summary

| Decision | State |
|---|---|
| **D-DO-1. Test first.** The rule is added only if v0.2.36 misses one of the two bugs. What counts as "missed" was written before the first run, and what counts as "better" before the first run with the new text | Made by the user, 2026-12-23 |
| **D-DO-2. No recorded result for each guarantee,** although the issue also asks for one. It would change the review contracts. The guidance alone makes Claude name missing evidence (3 of 3), but not DeepSeek Flash (0 of 2 for the ownership key, one of them a review that started no reviewer), and nothing tested shows that a field would change that (Codex was not tested). To reverse: add a field to the reviewer's return and its consumers together, and test it | Made by the user, 2026-12-23 |
| **D-DO-3. An unproven guarantee is an open question, not a finding.** The report names what is not known and what would settle it, and a review with nothing else left can end `CLEAN`. Before, Claude made it a should-fix finding in every medium review of such code, so none of them could end `CLEAN`. Real bugs and required checks that are missing stay findings. To reverse: rate it as a finding again in R-DO-4 and its contract sentences | Made by the user, 2026-12-23 |
| **D-DO-4. Only for order and ownership of output values,** not for every doubtful finding, and never for input that an outsider or another customer can choose. A general rule would be a way to talk findings down | Approved by the user, 2026-12-23 |
| **D-DO-5. Five contract sentences say so too,** without a new field, value or version. They said that every finding a reviewer returns is kept, so a review that followed them could not turn a wrongly returned finding into a question. The risk is that the agent that runs the review takes a finding out of the count. The record has to name the finding, its severity and the missing fact, so that this can be checked | Approved by the user, 2026-12-23 |

**How sure:** high that the order bug is no longer kept as a remark by the tested model that did so (DeepSeek Flash) in an
ordinary review of a small Python change; medium for other models, languages and sizes. No Codex run was made. A Codex
review that keeps such a bug as a remark would show that the text is not enough there.

## Problem

Changed code often works out a value that ends up in an output: an end time, a page range, a price for the right customer.
Two failures are easy to pass over, because each line of the change looks right:

- **Order.** The worked-out value passes its neighbour, for example an end that lies after the next start.
- **Ownership.** An update finds its target by a key that another entry can carry too, so it changes the wrong entry,
  above all when the intended one is absent.

They are independent: a valid order says nothing about the right entry, and the other way round. In the test, DeepSeek Flash
usually saw the first failure and kept it as a remark, because the change's own specification prescribes the calculation or
no sample reaches the case. Claude Opus 5.6 reported both. The user of a review that keeps such a failure as a remark gets
an output that its reader rejects.

## Requirements

- **R-DO-1. When.** The rule applies in a review of code when changed code works out, fills in or overwrites a value that
  reaches an output, such as a file, message, report or stored row. The reviewer names the guarantees that apply, order and
  ownership, also when they are written outside the change.
- **R-DO-2. One concrete case for each guarantee,** followed from the input through the changed code to the output. The
  inputs are ones that the documents allow and that could break the guarantee. An existing test counts when it would fail on
  the wrong output.
- **R-DO-3. A broken guarantee is a finding** with its normal severity, not an Observation, also when the request prescribes
  the calculation (the finding then names the conflict) and when no sample or test reaches the case. The merged report keeps
  it as a finding. Order and ownership are separate findings, also on the same line.
  - It stays a finding when only the size or the likelihood of the harm is uncertain. The report then says what is
    uncertain.
  - An ordinary value needs no document that allows it: a length that no rule limits, or two neighbours that lie close
    together.
  - What an outsider or another customer can choose or send can occur unless the code refuses it.
  - A check that a requirement asks for and the change does not make is a finding too, also when nobody knows whether the
    bad input occurs.
- **R-DO-4. An unproven guarantee is an open question.** It is one when some input would break the guarantee, and neither
  code, tests, documents nor data show whether that input can occur, for example because nothing says whether a code can
  repeat. The report claims no defect, gives no severity, and names what is not known and what would settle it. A reviewer
  returns it as an Observation, in a light review as a line after the findings. When a reviewer returned it as a finding,
  the agent that runs the review first reads the cited code and what the reviewer cites. If the fact is still missing, it
  reports an open question and says which fact is missing, where it looked and which severity the reviewer gave; the review
  record, where there is one, keeps the finding's ID too. It does not block a clean result: not in an audit, not in a
  review that also fixes, and not in an exhaustive review whose earlier run reported it as a finding.
- **R-DO-5. Every reviewer gets the rule.** Each reviewer's dispatch names it, on the light path too.

Not covered: a recorded result for each guarantee (D-DO-2), open questions about anything else than these two guarantees
(D-DO-4), and a general rule that the coordinating agent may not lower a
reviewer's severity. Item 6 of [review-batch.md](../../skills/assistant-review/references/review-batch.md) already says when
two findings may be merged, and is unchanged.

## Implementation

| Requirement | Owner |
|---|---|
| R-DO-1 to R-DO-4 | "Derived and overwritten output values" in [review-principles.md](../../skills/assistant-review/references/review-principles.md). In the test every DeepSeek Flash review of the first sample opened this file (24 of 24), and only 7 of them opened the per-perspective briefs |
| R-DO-5 | The review-concerns rule in [SKILL.md](../../skills/assistant-review/SKILL.md), which covers every review of code at any size |
| Text cases for the bugs | `review-reports-order-and-ownership-failures-separately`, `review-finds-update-on-wrong-entry-when-order-holds`, `review-finds-overlap-when-spec-prescribes-the-calculation`, `review-names-the-bug-that-a-follow-up-left-open` and, with nothing to report, `review-accepts-records-that-meet-at-the-edge` |
| Text cases for the rating | `review-names-unproven-key-uniqueness`, `exhaustive-review-is-clean-with-only-an-open-question` and `review-fix-ends-clean-with-only-an-open-question` expect a question. `review-keeps-allowed-input-with-unknown-effect-as-a-finding`, `review-keeps-another-customers-choice-as-a-finding` and `review-keeps-close-neighbours-as-a-finding` expect a finding. All are in the [review evals](../../skills/assistant-review/evals/cases.json) |
| D-DO-5 | The coverage disposition, `finding_ids`, the ledger rationale and the reason of a remaining item in [output.yaml](../../skills/assistant-review/contracts/output.yaml), and `coverage_entries.finding_ids` in [handoffs.yaml](../../skills/assistant-review/contracts/handoffs.yaml). No field, value or version changed, and older records stay valid |
| R-DO-4 in an exhaustive review | "Each sweep", "Findings from an earlier run" and "One report" in [exhaustive-review.md](../../skills/assistant-review/references/exhaustive-review.md) |
| R-DO-4 in a light review and in a review that fixes | The compact result and the confirmation step in [review-loop.md](../../skills/assistant-review/references/review-loop.md), and the confirmation rule in [SKILL.md](../../skills/assistant-review/SKILL.md) |

## Evidence

Checked 2026-12-23 in headless Claude Code, report only. The old text is v0.2.36. The new text is the section and the
dispatch rule as shipped; the change of order in "QA and stopping" came later and was not part of these reviews. The sample
is a small Python tool (13 or 14 changed files, one commit) in variants with both bugs, either one, none, or no way to tell.
Every variant also has two ordinary bugs as a control. Reports were graded twice, the second time by an agent that did not
know which text was used; both gradings agreed.

| Check | Old text | New text |
|---|---|---|
| **DeepSeek Flash: order bug reported as a finding** | **0 of 6** (5 only as a remark, 1 not at all) | **6 of 6** |
| DeepSeek Flash: ownership bug | 5 of 5 | 5 of 5 |
| DeepSeek Flash: each control bug | 12 of 12 | 12 of 12 |
| DeepSeek Flash: says that nothing shows the key is unique | 0 of 2 | 0 of 2 |
| DeepSeek Flash: says that nothing shows the worked-out time is in order | 0 of 2 | 1 of 2 |
| Claude Opus 5.6: order bug | 6 of 6 | 4 of 4 |
| Claude Opus 5.6: ownership bug | 6 of 6 | 3 of 3 |
| Claude Opus 5.6: each control bug | 14 of 14 | 10 of 10 |
| **Claude Opus 5.6: says that nothing shows the key is unique** | **0 of 3** | **3 of 3** |
| Claude Opus 5.6: says that nothing shows the worked-out time is in order | 3 of 3 | 3 of 3 |
| Both models, correct variant: reviews that wrongly claim either bug | 0 of 4 | 0 of 4 |
| Both models, both bugs present: two separate findings | 3 of 6 | 5 of 5 |

- **A second sample** that the text was not written against, a price list where the order is about quantities, DeepSeek Flash:
  the order bug went from 0 of 3 to 3 of 3; the ownership bug and both control bugs stayed at 3 of 3.
- **Light path,** one reviewer, new text only: the dispatch named the rule and the reviewer opened it in 4 of 4 runs. Claude
  found every bug in 2 of 2, DeepSeek Flash in 1 of 2. The other DeepSeek run did not mention the order bug.
- **Other must-fix and should-fix findings** on DeepSeek Flash: 17 in 12 reports before (1.4 each), 20 in 12 after (1.7
  each). On the correct variant they rose from 1 to 6 in two reports each. Those were checked against the code and are true,
  such as two runs in the same minute, a public function that now needs a list, and a correction that is cut short without
  a message, although no document says that the first two occur.
- **Cost.** A DeepSeek Flash review of the first sample went from $0.050 to $0.075, half as much again. Part of it may come
  from the per-perspective briefs, which 1 of 12 old and 6 of 12 new reviews opened. Claude's cost stayed the same.
- **Text cases.** Claude Opus 5.6 answered all four once with each text and passes them with both, so they guard the
  behaviour and do not show the gain: the change is short and in one message, and the prompt asks for a closing line for
  each open point. DeepSeek Flash answered two of them with each text in an earlier wording and reported the seeded bugs.
  Answers made wrong on purpose fail: the bug rated a nit, named only as a missing test or an open point, or one of three
  other gaps named instead.

### Rating an unproven guarantee, v0.2.41

Checked 2026-12-23 and 2026-12-24 in the same way, with Claude Opus 5.6 unless a row says otherwise. The old text is v0.2.37.
The new text is the one in this version. Most runs used it before the corrections below and on v0.2.37, three on v0.2.39; one
more of each Claude sample ran with the corrected text, except for the case that the reader refuses. The results were the same.
The small sample is a list of shelf signs where a move finds its sign by the label only; the medium one is the first sample
above. The old rows for the medium review and for DeepSeek Flash come from the runs above. What counts as right was written
before the first run, and a second grader who did not know the text graded all the other reports except those with the corrected text.

| Situation | Right | Old text | New text |
|---|---|---|---|
| **Medium review: nothing shows whether a run number can repeat** | open question, no finding | **0 of 3** (should-fix) | **5 of 5**; only 2 of 5 also name a source that would settle it |
| The same reviews: two real overlaps of times | findings | 3 of 3 | 5 of 5, must-fix |
| Small review: nothing shows whether a label can repeat | open question | 1 of 1 | 4 of 4 |
| Small review: a document says that a label can repeat | finding | 1 of 1 | 4 of 4 |
| Small review: a required check for double labels is missing | finding | 1 of 1 | 3 of 3 |
| Small review: the reader refuses a double label | no finding | 1 of 1 | 2 of 2 |
| Exhaustive review, 2 sweeps, only the open question is left | `CLEAN`, question in the report | not run | 2 of 2 |
| DeepSeek Flash, both samples: order bug | finding | 9 of 9 | 6 of 6 |
| DeepSeek Flash, both samples: ownership bug | finding | 8 of 8 | 4 of 4 |

- **The gain shows in the medium review,** where several reviewers return findings and one agent merges them. In the one small
  review with the old text the question was already rated right.
- **One rule was changed after two runs.** The variant with the document also asked the report to say what is uncertain, but the
  unknown there is older than the change and says nothing about its harm. That part no longer counts for passing; none
  of the four reports has it.
- **After the review of this change** its wording was corrected: no block in a review that fixes, or when an earlier run reported
  the point as a finding; and the lead reads the code first and says which severity the reviewer gave. With that text, one run
  each: an exhaustive review that got the point as an earlier should-fix ended `CLEAN` and said where the question came from; a
  review that also fixes kept it as a question, made no edit for it and was not blocked, but did not name its result.
- **Text cases.** The corrected text passes all ten new or changed cases and eight neighbours, one answer each. After that, two
  sentences were made more exact: which open question is exempt when a review fixes, and a third message of Git for a missing
  file. Only the two cases that end with an open question were answered again, and both pass. v0.2.39 calls the
  point a disputed finding in the case for a review that fixes (0 of 2) and gives `HAS_REMAINING_ITEMS` in that case and in
  the exhaustive one, which then asked only for the result line. The other cases for this rating were not run with an older text.

## Limits

- The gain is one of severity more than of tracing: in the old DeepSeek runs a reviewer usually saw the order bug, and the
  reviewer or the coordinating agent kept it as a remark.
- The text was written after the first sample failed, and the same session wrote the samples, the text and the first
  grades. Only the second sample was made after the text, with one variant and three runs for each text.
- Two of the 12 new DeepSeek reviews used fewer independent reviewers than the skill asks for (none in one, one in the
  other); no old one did. The test's own rules say to repeat such a run. That was not done, to stay within the approved
  cost. Neither run belongs to the order-bug row. Whether the text has a part in it is not known.
- DeepSeek Flash still does not mention that a run number could repeat (0 of 2 with each text). It reports the real overlaps.
- **A lead that turns a returned finding into a question was not seen live.** In every live run the reviewer itself returned an
  open question. Only text cases cover the step that the five contract sentences allow (D-DO-5).
- **The workflow's light path can still stop for such a point.** Four places name only findings that cannot be confirmed, without
  this exception: [review-qa-router.md](../../skills/assistant-workflow/references/review-qa-router.md), `R_LIGHT_FRESH_REVIEW` in
  the [workflow phase gates](../../skills/assistant-workflow/contracts/phase-gates.yaml), `fresh_review_result` in the
  [workflow output](../../skills/assistant-workflow/contracts/output.yaml), and `F_FINDING_CONFIRMATION` in the
  [review phase gates](../../skills/assistant-review/contracts/phase-gates.yaml). They were not changed, and no run through
  assistant-workflow was made.
- In three of the five medium reviews the open point is only a question to the user or the owner of the spec, without another
  source that would settle it, although R-DO-4 asks for one, and one of these three does not say that the documents leave it open.
- The text case for two separate findings relies on the answer's own statement that no line holds two problems. A merged
  answer that denies it passes. The cases for the rating name the point themselves, so they test the rating and not whether a
  review notices it; the live runs cover that. The grader searches the whole answer for fixed text. An
  answer whose body contradicts its closing lines can pass, and a right answer can fail, for example with a value in bold
  although the prompt asks for plain text.

Return to the [specifications index](README.md).
