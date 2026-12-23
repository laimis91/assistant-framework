# Derived and overwritten output values

Status: **Implemented** in `assistant-review`, v0.2.37. Approved by the user 2026-12-23 on the condition that a test first
shows the current skill missing such a bug, which it did ([Evidence](#evidence)). Request:
[issue 185](https://github.com/laimis91/assistant-framework/issues/185).

## Decision summary

**Ask:** should every review also have to record a result for each guarantee (D-DO-2)? Recommended: no, keep the guidance
alone. Both choices can be undone later.

| Decision | State |
|---|---|
| **D-DO-1. Test first.** The rule is added only if v0.2.36 misses one of the two bugs. What counts as "missed" and as "better" was written before the runs | Made by the user, 2026-12-23 |
| **D-DO-2. A recorded result for each guarantee,** as the issue also asks. It would change the review contracts, so it was left out of this version. The guidance alone makes Claude name missing evidence (3 of 3), but not DeepSeek Flash (0 of 2 for the ownership key). Options: **1. leave it out (recommended)**, because Claude meets the criterion and the field would make every review longer (Codex was not tested); 2. add a field to the reviewer's return and its consumers, and test it | **Owed by the user** |

**How sure:** high that the order bug is no longer kept as a remark by the tested model that did so (DeepSeek Flash) in an
ordinary review of a small Python change; medium for other models, languages and sizes. No Codex run was made. A Codex
review that keeps such a bug as a remark would show that the text is not enough there.

## Problem

Changed code often works out a value that ends up in an output: an end time, a page range, a price for the right customer.
Two failures are easy to pass over, because each line of the change looks right:

- **Order.** The worked-out value passes its neighbour, for example an end that lies after the next start.
- **Ownership.** An update finds its target by a key that another entry can carry too, so it changes the wrong entry,
  above all when the intended one is absent.

They are independent: a valid order says nothing about the right entry, and the other way round. In the test, reviewers
usually saw the first failure and then kept it as a remark, because the change's own specification prescribes the
calculation or no sample reaches the case. The user of such a review gets an output that its reader rejects.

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
- **R-DO-4. Missing evidence is said.** When code, tests and documents do not show whether a guarantee holds, the report says
  so and names what would settle it.
- **R-DO-5. Every reviewer gets the rule.** Each reviewer's dispatch names it, on the light path too.

Not covered: a recorded result for each guarantee (D-DO-2), and a general rule that the coordinating agent may not lower a
reviewer's severity. Item 6 of [review-batch.md](../../skills/assistant-review/references/review-batch.md) already says when
two findings may be merged, and is unchanged.

## Implementation

| Requirement | Owner |
|---|---|
| R-DO-1 to R-DO-4 | "Derived and overwritten output values" in [review-principles.md](../../skills/assistant-review/references/review-principles.md). In the test this file reached nearly every reviewer, while the smaller model never loaded the per-perspective briefs |
| R-DO-5 | The review-concerns rule in [SKILL.md](../../skills/assistant-review/SKILL.md), which covers every review of code at any size |
| Text cases | `review-reports-order-and-ownership-failures-separately`, `review-finds-update-on-wrong-entry-when-order-holds`, `review-finds-overlap-when-spec-prescribes-the-calculation` and `review-names-unproven-key-uniqueness` in the [review evals](../../skills/assistant-review/evals/cases.json) |

No contract file changed.

## Evidence

Checked 2026-12-23 in headless Claude Code, report only, with fresh reviewers in each run. The old text is v0.2.36. The sample
is a small Python tool (14 changed files, one commit) in variants with both bugs, either one, none, or no way to tell. Every
variant also has two ordinary bugs as a control. Reports were graded twice, the second time by an agent that did not know
which text was used; both gradings agreed.

| Check | Old text | New text |
|---|---|---|
| **DeepSeek Flash: order bug reported as a finding** | **0 of 6** (5 only as a remark, 1 not at all) | **6 of 6** |
| DeepSeek Flash: ownership bug | 5 of 5 | 5 of 5 |
| DeepSeek Flash: each control bug | 12 of 12 | 12 of 12 |
| DeepSeek Flash: says that nothing shows the key is unique | 0 of 2 | 0 of 2 |
| Claude Opus 5.6: order bug | 6 of 6 | 4 of 4 |
| Claude Opus 5.6: ownership bug | 6 of 6 | 3 of 3 |
| Claude Opus 5.6: each control bug | 14 of 14 | 10 of 10 |
| **Claude Opus 5.6: says that nothing shows the key is unique** | **0 of 3** | **3 of 3** |
| Both models, correct variant: reviews that wrongly claim either bug | 0 of 4 | 0 of 4 |
| Both models, both bugs present: two separate findings | 3 of 6 | 5 of 5 |

- **A second sample** that the text was not written against, a price list where the order is about quantities, DeepSeek Flash:
  the order bug went from 0 of 3 to 3 of 3; the ownership bug and both control bugs stayed at 3 of 3.
- **Light path,** one reviewer, new text only: the dispatch named the rule and the reviewer opened it in 4 of 4 runs. Claude
  found every bug in 2 of 2, DeepSeek Flash in 1 of 2. The other DeepSeek run did not mention the order bug.
- **Other findings** per report did not grow on DeepSeek Flash (1.8 before, 1.7 after). Its reviews cost about 45% more
  tokens' worth of money ($0.07 instead of $0.05); Claude's cost the same.
- **Text cases.** Claude Opus 5.6 and DeepSeek Flash pass them with the old text too, because a short change in one message
  hides nothing. They guard the behaviour and do not show the gain. In each of the four, an answer made wrong on
  purpose fails.

## Limits

- The gain is about severity more than about tracing: in the old runs a reviewer usually saw the order bug, and the
  coordinating agent or the reviewer kept it as a remark.
- The text was written after seeing the first sample fail. Only the second sample is independent of it, with one variant and
  three runs for each text.
- One run with the new text reviewed without any independent reviewer, which the skill does not allow. That happened on the
  variant without evidence and is not caused by this rule.

Return to the [specifications index](README.md).
