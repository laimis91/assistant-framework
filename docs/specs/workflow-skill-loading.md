# Workflow loads Verification and Review by name

Status: **Accepted** by the user 2026-12-14 (fix PR approved on the decision card after the root-cause experiments below). Implemented in `assistant-workflow` and `assistant-skill-creator`, v0.2.13.

## Decision summary

| Decision | Choice | Why |
|---|---|---|
| D-WL-1. Where the load instructions live | In the skill text (Workflow steps 2 and 5, a top section in skill-creator), not in project or global instructions | Skill text reaches Claude and Codex, local and cloud sessions. In the 2026-12-14 test, a line inside skill-creator raised Verification loading as much as the same line in CLAUDE.md (3 of 3 runs each) |
| D-WL-2. Who routes to Verification and Review | Workflow, as its orchestrator role already says; Verification stays a selector and does not route to Review | Matches skill-creator's ownership line and Verification's "does not establish independent review" |
| D-WL-3. Whether an accepted spec approves the build plan | No. It approves what to build; a medium or larger build still presents its plan for approval | Test runs treated "The spec is accepted, so it serves as the approved design" as plan approval under "Reuse existing approval within its scope" |

## Problem

Five skill builds in a row (#136, #138, #140, #142, #144) ran one review pass and no round 2, although `assistant-review` requires at least two sibling-blind fresh passes for medium or larger work. The observability build said it loaded only `assistant-skill-creator`.

Evidence, 2026-12-14, headless Claude Code on the owner's Mac, build prompt for the observability skill at commit 7e2c2b4, repository plugin only:

- First test (9 runs, 40-turn cap). Workflow loaded before the first edit in 9 of 9 runs. Verification loaded in 1 of 3 runs on unchanged main and 3 of 3 with either a CLAUDE.md line or a skill-creator top section. No run stopped for plan approval.
- Review-stage test (3 runs on unchanged main, 120-turn cap, shell and subagents allowed). No run loaded `assistant-review`. Every round used one reviewer; all ran re-reviews after fixes, as Workflow step 5 says. Step 5 never named `assistant-review`, which appeared only in Workflow's `requires` list.

Limits: a Mac CLI, not a cloud thread; few runs; the cloud thread's own context (task prompt, platform instructions, a spec row that said "One fresh independent review") was not reproduced.

## Requirements

- **R-WL-1.** Workflow step 2 opens with an instruction to load `assistant-verification` before the plan and the first edit, except for trivial work.
- **R-WL-2.** Workflow step 5 opens with an instruction to load `assistant-review`, and names its pass rule: medium or larger work gets at least two sibling-blind fresh passes, then a fresh round 2 after fixes.
- **R-WL-3.** Workflow step 2 says an accepted specification or design approves what to build, not the implementation plan.
- **R-WL-4.** `assistant-skill-creator` opens with a "Before the first edit" section that loads `assistant-workflow` and `assistant-verification` for repository skill changes.
- **R-WL-5.** Skill specification verification tables name review as "Formal review as `assistant-review` requires", never a fixed count of one.

## Verification

| Check | When |
|---|---|
| Skill validator, containment check, plugin sync check and the affected contract suites | Before the pull request is marked ready |
| Formal review as `assistant-review` requires (at least two sibling-blind fresh passes, then a fresh round 2 after fixes) | Before the pull request is marked ready |
| Rerun of the review-stage test against this change | Owed; not run (the owner chose the fix without a rerun) |

Return to the [specifications index](README.md).
