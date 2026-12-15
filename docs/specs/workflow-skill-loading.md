# Workflow loads Verification and Review by name

Status: **Accepted** by the user 2026-12-15 (the fix was approved on a decision card after the root-cause experiments below). Implemented in `assistant-workflow` and `assistant-skill-creator`, v0.2.14, pending its pull request.

## Decision summary

- **Decisions**:

  | ID | Decision | Options | Recommendation or outcome |
  |---|---|---|---|
  | D-WL-1 | Where the load instructions live | Project or global instructions; repository CLAUDE.md and AGENTS.md; the skill text | Made 2026-12-15 (fix approved by the user on the decision card): the skill text (Workflow steps 2 and 5, an early section in skill-creator). It reaches Claude and Codex, local and cloud sessions. In the first test, a section inside skill-creator raised Verification loading as much as the same line in CLAUDE.md (3 of 3 runs each). |
  | D-WL-2 | Who routes to Verification and Review | Workflow; Verification routes on to Review | Made 2026-12-15: Workflow, as skill-creator's ownership line already says. Verification stays a selector; its own text says its result "does not establish independent review". |
  | D-WL-3 | Whether an accepted spec approves the build plan | Yes, as existing approval; no, it approves what to build | Made 2026-12-15: no. Where Workflow requires an approved plan, the plan still goes for approval. Test runs reused the spec as approval ("The spec is accepted, so it serves as the approved design") under "Reuse existing approval within its scope". |

- **How sure**: the cause is supported by 12 runs (9 in the first test, 3 in the review-stage test) of a headless Claude Code CLI on the owner's Mac, not a cloud thread; the cloud thread's own context (task prompt, platform instructions, a spec row reading "One fresh independent review") was not reproduced. Whether the fix makes runs load `assistant-review` and use two or more passes is not yet measured: a rerun of the review-stage test against this change is owed.

## Problem

Five skill builds in a row (#136, #138, #140, #142, #144) ran one review pass and no round 2, although `assistant-review` requires at least two sibling-blind fresh passes for medium or larger work. The observability build said it loaded only `assistant-skill-creator`.

Evidence, 2026-12-14, headless Claude Code on the owner's Mac, build prompt for the observability skill at commit 7e2c2b4, repository plugin only:

- First test (9 runs, 40-turn cap). Workflow loaded before the first edit in 9 of 9 runs. Verification loaded in 1 of 3 runs on unchanged main and 3 of 3 with either a CLAUDE.md line or a skill-creator top section. No run stopped for plan approval.
- Review-stage test (3 runs on unchanged main, 120-turn cap, shell and subagents allowed). No run loaded `assistant-review`. Every round used one reviewer; all ran re-reviews after fixes, as Workflow step 5 says. Step 5 never named `assistant-review`; Workflow's SKILL.md named it only in its `requires` list, and the Review phase reference (`references/phases/review.md`) that does say to load it was not reached by any run.

Limits are stated under How sure.

## Requirements

- **R-WL-1.** Workflow step 2 opens with an instruction to load `assistant-verification` before the plan and the first edit, except for trivial work.
- **R-WL-2.** Workflow step 5 opens with an instruction to load `assistant-review`, and names its pass rule: medium or larger work gets at least two sibling-blind fresh passes, and any size gets a fresh round 2 after fixes. The Review phase reference describes the final acceptance review as a batch with the passes `assistant-review` sets, not as one review.
- **R-WL-3.** Where Workflow requires an approved plan, step 2 and the Plan phase reference say an accepted specification or design approves what to build, not the implementation plan.
- **R-WL-4.** `assistant-skill-creator` has a "Before the first edit" section, before "Choose the operation", that loads `assistant-workflow` and `assistant-verification` for repository skill changes.
- **R-WL-5.** Skill specification verification tables name review as "Formal review as `assistant-review` requires", never a fixed count of one.

## Verification

| Check | When |
|---|---|
| Skill validator, containment check, plugin sync check and the affected contract suites | Before the pull request is marked ready |
| Formal review as `assistant-review` requires (at least two sibling-blind fresh passes for this size, then a fresh round 2 after fixes) | Before the pull request is marked ready |
| Rerun of the review-stage test against this change | Owed; not run (the owner chose the fix without a rerun) |

Return to the [specifications index](README.md).
