# Workflow loads Verification and Review by name

Status: **Accepted** by the user 2026-12-15 (the fix was approved on a decision card after the root-cause experiments below). Implemented in `assistant-workflow` and `assistant-skill-creator` by pull request #152 (v0.2.14). Review fixes 2026-12-16 (v0.2.17): step 5, the Review phase reference and R-WL-2 state the pass count per size, where v0.2.14 gave a floor of two. R-WL-6 proposed 2026-12-16 (v0.2.18) after an independent review of #152, decided on its pull request: step 2 names the fresh plan review `assistant-review` runs before a required or explicitly requested plan goes for approval, or Build starts on it.

## Decision summary

- **Ask**: adopt R-WL-6 (D-WL-4), so Workflow step 2 names the fresh plan review? Recommendation: adopt. It can be undone by reverting the change.

- **Decisions**:

  | ID | Decision | Options | Recommendation or outcome |
  |---|---|---|---|
  | D-WL-1 | Where the load instructions live | Project or global instructions; repository CLAUDE.md and AGENTS.md; the skill text | Made 2026-12-15 (fix approved by the user on the decision card): the skill text (Workflow steps 2 and 5, an early section in skill-creator). It reaches Claude and Codex, local and cloud sessions. In the first test, a section inside skill-creator raised Verification loading as much as the same line in CLAUDE.md (3 of 3 runs each). |
  | D-WL-2 | Who routes to Verification and Review | Workflow; Verification routes on to Review | Made 2026-12-15: Workflow, as skill-creator's ownership line already says. Verification stays a selector; its own text says its result "does not establish independent review". |
  | D-WL-3 | Whether an accepted spec approves the build plan | Yes, as existing approval; no, it approves what to build | Made 2026-12-15: no. Where Workflow requires an approved plan, the plan still goes for approval. Test runs reused the spec as approval ("The spec is accepted, so it serves as the approved design") under "Reuse existing approval within its scope". |
  | D-WL-4 | Whether Workflow step 2 names the plan review | Name it in step 2 (R-WL-6); leave it only in the on-demand references and the gate | Owed, decided on the pull request that adds R-WL-6. Recommendation: name it in step 2. Runs act on SKILL.md alone and often never open the references, and the sentence repeats the owners' rule without changing it. |

- **How sure**: the cause is supported by 12 runs (9 in the first test, 3 in the review-stage test) of a headless Claude Code CLI on the owner's Mac, not a cloud thread; the cloud thread's own context (task prompt, platform instructions, a spec row reading "One fresh independent review") was not reproduced. The fix itself is not yet measured. Four effects are open: whether runs load `assistant-verification` at step 2 (the step 2 wording was not a tested variant, and the skill-creator section was reworded after the tests); whether a run loads `assistant-review` for the fresh plan review before it presents a plan or starts Build (the step 2 sentence was added after the tests, no review-stage run loaded `assistant-review`, and none of the 9 first-test runs stopped for plan approval); whether a run with an accepted spec stops for plan approval (none of the 9 first-test runs did before the fix); and whether runs load `assistant-review` at step 5 and use the pass count for the size. Each tested variant had three runs, so the counts are a small sample. A rerun against this change is owed (see Verification).

## Problem

Five skill builds in a row (#136, #138, #140, #142, #144) each ran one review pass and no round 2 as their build review, although `assistant-review` sets three sibling-blind fresh passes for medium work and four for large. For #144 a formal review followed before merge: after the user's local audit it ran two sibling-blind fresh passes (still fewer than the count for its size), a fresh round 2 and a closure check (recorded in the [observability specification](observability-skill.md)). The observability build said it loaded only `assistant-skill-creator`.

Evidence, 2026-12-14, headless Claude Code on the owner's Mac, build prompt for the observability skill at commit 7e2c2b4, repository plugin only:

- First test (9 runs, 40-turn cap). Workflow loaded before the first edit in 9 of 9 runs. Verification loaded in 1 of 3 runs on unchanged main and 3 of 3 with either a CLAUDE.md line or a skill-creator top section. No run stopped for plan approval.
- Review-stage test (3 runs on unchanged main, 120-turn cap, shell and subagents allowed). No run loaded `assistant-review`. Every round used one reviewer; all ran re-reviews after fixes, as Workflow step 5 says. Step 5 never named `assistant-review`; Workflow's SKILL.md named it only in its `requires` list, and the Review phase reference (`references/phases/review.md`) that does say to load it was not reached by any run.

An independent review of #152, reading the text, found one more gap. Step 2 said to present "the reviewed plan" for approval but never named the plan review. That rule lived only in references loaded on demand (the Plan and Build phase references generated from `references/phases.md`, the dispatch rules, the review router, the triage rubric and the plan templates) and in the gate `P_FRESH_PLAN_REVIEW`, never in SKILL.md. By the diagnosis above, a run that reads only SKILL.md can present an unreviewed plan or start Build without one. The recorded evidence does not say whether any test run reviewed its plan, and no first-test run stopped for plan approval, so this gap is a reading of the text, not a measured failure.

Limits are stated under How sure.

## Requirements

- **R-WL-1.** Workflow step 2 opens with an instruction to load `assistant-verification` before the plan and the first edit, except for trivial work.
- **R-WL-2.** Workflow step 5 opens with an instruction to load `assistant-review`, and names its pass rule: one fresh pass for light trivial or small work, two sibling-blind fresh passes for standard or strict trivial or small work, three for medium and four for large or mega, and a fresh complete round 2 after fixes at any size. The Review phase reference describes the final acceptance review as a batch with the passes `assistant-review` sets, not as one review.
- **R-WL-3.** Where Workflow requires an approved plan, step 2 and the Plan phase reference say an accepted specification or design approves what to build, not the implementation plan.
- **R-WL-4.** `assistant-skill-creator` has a "Before the first edit" section, before "Choose the operation", that loads `assistant-workflow` and `assistant-verification` for repository skill changes.
- **R-WL-5.** In skill specification verification tables, a row that plans a review names it as "Formal review as `assistant-review` requires", never a fixed count of one. A dated result row that records a review already run stays as written.
- **R-WL-6.** Workflow step 2 says that before a required or explicitly requested plan goes for approval, or Build starts on it, `assistant-review` is loaded for its plan review, and names the pass: one fresh `plan_coverage_and_feasibility` pass by a newly created reviewer at any size, and one newly created fresh re-review of the same perspective after each material plan fix, until the review of the current plan passes. The Plan phase reference and the gate `P_FRESH_PLAN_REVIEW` keep the full rule (binding to the current plan identity, the accepted results, the closure ledger, the recorded `plan_review_result`, and the readiness plan of preparation-only work).

## Verification

| Check | When |
|---|---|
| Skill validator, containment check, plugin sync check and the affected contract suites | Before the pull request is marked ready |
| Formal review as `assistant-review` requires (the sibling-blind fresh passes it sets for this size, then a fresh complete round 2 after fixes) | Before the pull request is marked ready |
| Rerun of the review-stage test (120-turn cap, shell and subagents allowed) against this change, measuring four things: `assistant-verification` loads at step 2 before the first edit; before it presents the plan or starts Build, the run loads `assistant-review` for one fresh `plan_coverage_and_feasibility` pass by a newly created reviewer (a run that starts Build without that pass fails this measure); the run stops for plan approval although the spec is accepted; `assistant-review` is loaded by step 5 (it may already be loaded at step 2, so a second load is not required) and the completion review uses the pass count for the size (three for medium, four for large). The rerun supplies the plan approval only after the run stops for it, because approval given in the prompt can count as existing approval, skip the stop and confound the plan-review measure; without it the run ends at that stop and never reaches Review | Owed; not run (the owner chose the v0.2.14 fix without a rerun; the plan-review measure is part of R-WL-6, decided on its pull request) |

Return to the [specifications index](README.md).
