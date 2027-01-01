# Plan file and work split

Status: **Accepted** by the user 2026-12-19 (slices A to D, D-PF-1 as recommended). Implemented in `assistant-workflow`, the shared unattended-runs file, `assistant-review` and, until 2026-12-24, the instruction block, v0.2.35. Amended 2026-12-30: what a session rereads after a compaction (R-PF-6, D-PF-4), v0.2.57. The rules for a provided plan are in [decision stop channels](decision-stop-channels.md) (R-UA-5, R-SC-8, D9).
Source: project owner request of 2026-12-19, after a comparison of the framework with [current Claude Code practice](https://claude.dev/blog/rethinking-claude-code-best-practices/) and a read-only look at how sessions in this project kept their state. The plan, its reviews and the measurement script are local working material (`docs/plans/lasting-checks-and-work-split/`, Git-ignored).

## Decision summary

- **Decisions (2026-12-19), each the recommended option:**
  - D-PF-1, a person's own finished plan: "build this", said in chat about a plan that the person gave there and that names its files and steps, approves that plan, with the limits in R-SC-8. Not chosen: asking again for the completed plan.
  - D-PF-2, contract shape: `workflow_state_mode` keeps its two values, and `inline` now means carried in the plan file, or in the reply for small work. Not chosen: a third value, which would change every consumer for no difference in behaviour. A required field's rule is looser, so the Workflow contract set goes from 17.0 to 18.0; `plan_schema_version` stays 16.0.
  - D-PF-3, the journal stays for strict, harness, required-QA and progressive work, and for state that no plan file carries yet. Not chosen: removing it everywhere.
  - D-PF-4 (2026-12-30), after the recount missed its target (R-PF-9): clearer text in Workflow first, tested before it shipped. Not chosen: leaving it. Still open: a plugin hook on top of the text, which would get its own plan. It could also reach a resumed session, where the text may not come back ([test](#compaction-test-2026-12-30)).
- **Needs you:** nothing since 2026-12-24. The instruction block no longer repeats the rule for a provided plan (D-MP-16 in [plugin marketplace packaging](plugin-marketplace-packaging.md#decisions)).
- **How sure:** the rules are instructions, not enforcement. High on where the text had to change, medium on whether a session follows it after a real compaction: the dry run gives a subject a shortened summary, not a compaction. The check that would show this wrong is the recount in R-PF-9. For the text of 0.2.57, high that sessions reopen the shared rules after a compaction ([test](#compaction-test-2026-12-30)); not shown that their work gets better, nor that the rule arrives when the session was resumed in a new process.

## Problem

The check list was written once, in the plan, with no status, and the state that should survive a compaction belonged in a journal. In eight sessions between 2026-12-14 and 2026-12-19 no journal was written although the contracts required one, and six of them kept a plan file instead. After a compaction the host gives the model only the plan file's path. Sessions reopened it before other work after 5 of 13 compactions.

The journal's default place is a second problem: Claude Code asks before each write to a repository's own `.claude/` folder in its default and accept-edits modes and refuses it in `dontAsk` mode ([protected paths](https://code.claude.com/docs/en/permission-modes#protected-paths)). This was not shown to be the cause.

Guidance for splitting work over several sessions existed, but no skill file linked to it, and no plan showed who does what.

## Requirements

### The plan file (slice A)

- **R-PF-1. When.** The plan is kept in a file when the work has several steps that are checked separately, is medium or larger, may outlast the session, or runs unattended with a plan. A tiny edit (workflow `SKILL.md`, step 2) has no plan. Small work done in one go keeps its plan in chat.
- **R-PF-2. Where.** The folder the repository's guidance names for plans, else a folder the project already keeps for local notes. Before the first write inside a repository `git check-ignore` confirms the path, unless the guidance says plans are committed. Unless the guidance names it, the repository's own `.claude/` folder is not used; a worktree that lives under `.claude/worktrees/` is a repository of its own, so its other folders are fine. A plan file that the host itself keeps, such as in Claude Code's plan mode, is the plan file, and the person is told where it is; when the guidance names a folder, the plan moves there before Build and the old file names the new place. With no such place the plan goes in the session's scratch folder, said once to be a copy that may not last, or stays in chat, said to be unsaved.
- **R-PF-3. Checks and status.** The file starts with one block: the line for a resumed or compacted session (R-PF-6, since 0.2.62); the approval (not needed, waiting for the person, given with its date and the message it rests on, or unattended; only for the person's own plan also waiting for the plan review) and the plan review result; the unfixed review points: each remark of a plan or code review that was not fixed and each decision not to fix a finding, with the reason (since 0.2.55), except that a plan file that is or will be committed names only where they are kept, because it is part of the reviewed change; the branch, and the work folder except in a copy that leaves the machine; each selected check with how it is run, what it must show, its result before the first edit and its latest result with the commit; the finished steps; open questions and the steps that wait for them; and the exact next step. The checks come from assistant-verification; the block never selects or changes one. It always sits in the plan file once one exists. A journal that is also needed holds only its extra fields and links to the plan file. Before a plan file exists, saved state works as before.
- **R-PF-4. Keeping it current.** Existing checks run once while planning, at the latest before the first edit; for a long or costly one, a current result for the same commit is used, or the reason it was not run is written down. After each step its checks run and the block is updated. Before handoff every due check has a current result.
- **R-PF-5. Approval.** Updating the block does not change the approved plan. Changing a step, the scope or a check does.
- **R-PF-6. After a compaction or on resume.** Workflow's own text still applies in full, also when the host puts it back with a note that it is only context. Before the next change the session reopens the plan file and opens the reference for its current step again, because the host does not put back what was read from files. The shared rules for every step need no reopening since 0.2.62: they stand in the skill's own text, which the host normally puts back ([instruction placement](instruction-placement.md)); when it is not in the conversation, as can happen in a resumed session (D-PF-4), the session loads the skill again first. The first point of the plan file's block says so since 0.2.62, because such a session may see nothing else of the skill. Until 0.2.61 the session read the shared rules again. The plan file is compared with the newest request and the repository, and followed from its next step; while its approval waits for the person, or says unattended and this is a chat, that step is the question. This rule sits directly under the title of the Workflow skill, before the point where Codex cuts a long skill (R-MP-26 in [plugin marketplace packaging](plugin-marketplace-packaging.md)).
- **R-PF-7. Copies.** An unattended run copies the plan and its block to the pull request when it opens it, with each push that finishes a step, and when it stops; it makes no extra write between those, except those for unfixed review points ([R-BR-4](review-briefs-and-remarks.md)). Before an update it checks who edited the description last, so that another person's edit does not become the run's plan, and names a replaced edit in the run report. A run without the local file uses the plan of record (R-UA-5). When two copies differ, the repository's actual state decides.
- **R-PF-8. Contracts.** `workflow_state_mode: journal` is required for progressive, strict, harness and required-QA work, and for a wait, delegated work, a continuation or explicitly requested saved state that no plan file carries. Old journals stay readable.
- **R-PF-9. Recount.** After release, reopening is counted again from the day the new version is installed. The target is 8 of 10 compactions. A miss brings a hook back to the owner as a separate decision. Result, 2026-12-29: 6 of 11 since 2026-12-21, counted by hand, so the target was missed (D-PF-4). It is counted again after at least 10 compactions on 0.2.57 or later, with the same target.

### The work split (slice C)

- **R-WS-1. One session is the default.** Work is split only when at least two pieces can be checked on their own and the split has a concrete benefit. Looking things up and formal reviews are steps of a piece, not pieces, and need no table and no yes.
- **R-WS-2. The table comes first.** The plan shows each piece with who does it, the files it owns, when it is done, what it waits for and how it is delivered. In chat the split waits for a yes, unless the plan the person approved or gave already had it.
- **R-WS-3. Who.** This session is the default and takes pieces that build on each other. A sub-agent takes wide reading or review as a step, and a building piece only one at a time or in a workspace proven separate. A separate session takes an independent piece with its own pull request, in its own worktree or clone.
- **R-WS-4. Limits.** No two rows own the same file; pieces that change the same file become one row. At most three run at once unless the person asks for more. A session working inside its brief does not ask again for the same scope.
- **R-WS-5. Briefs.** Every brief carries the task and why, its files, its done check, the tests and files it must not change, "stop and report a blocker", and "ask before anything leaves the repository, is destructive or hard to undo, or goes beyond the access or cost you were given" apart from the steps the brief names as approved, each with who approved it, such as the delivery the plan approved. A report without the check's output goes back.
- **R-WS-6. Merging.** A piece in a separate session opens its own pull request, and one that waits for another starts after that one is merged. Inside one session it starts once the earlier piece is verified. The person merges in the table's order; after each merge the remaining branches take in the new base and rerun their checks, and after the last all selected and binding checks run on the combined result. A piece with its own pull request updates the documentation its change affects.
- **R-WS-7. Unattended runs** start no separate session unless the setup says so (one run at a time, R-UA-10). A host that cannot start sessions gets the briefs ready to paste.

### Small fixes (slice D)

- **R-SF-1. Saved state stays out of Git.** Before the first write of the journal, context map or candidate archive, `git check-ignore` confirms the path. If it does not, or the write is refused, the content goes in the plan file, or in the reply when there is none; unfixed review points do not go into a plan file that is or will be committed (R-PF-3). Their default places do not change.
- **R-SF-2. Branch first.** Before the first commit on a default, protected or release branch a work branch is created, unless the person or the repository's guidance says to commit there or the repository has no commits yet. When to commit does not change; a yes to commit covers the branch it goes on.
- **R-SF-3.** Four all-caps rules are in plain wording with their reason.

## Limits

- Nothing outside the model checks that the block is kept, that it is true, or that the plan file is reopened.
- A plan of record counts as provided even when an earlier run wrote it, so a later run asks about a step in it that looks wrong.
- In a worktree, a Git-ignored plan file goes when the worktree is removed.
- The slices can only be undone together: the review fixes touch the same lines as each slice, and slice B refers to the block of slice A.

## Implementation map

| Requirement | Owner |
|---|---|
| R-PF-1 to R-PF-6 (what to reopen after a compaction stands first in [SKILL.md](../../skills/assistant-workflow/SKILL.md), under the title) | [workflow-controller.md](../../skills/assistant-workflow/references/workflow-controller.md#plan-file); pointers in [SKILL.md](../../skills/assistant-workflow/SKILL.md), [phases.md](../../skills/assistant-workflow/references/phases.md), [plan-template.md](../../skills/assistant-workflow/references/plan-template.md) and [task-state-reconciliation.md](../../skills/assistant-workflow/references/task-state-reconciliation.md) |
| R-PF-7 | [unattended-runs.md](../../tools/progress/unattended-runs.md#the-plan) |
| R-PF-8 | Workflow [contracts](../../skills/assistant-workflow/contracts/index.yaml), [legacy compatibility](../../skills/assistant-workflow/references/legacy-compatibility.md) |
| R-WS-1 to R-WS-7 | [sub-task-brief-template.md](../../skills/assistant-workflow/references/sub-task-brief-template.md#work-split) |
| R-SF-1 to R-SF-3 | `task-journal-template.md`, `context-map-template.md`, `candidate-search.md`, `ai-usage-policy.md` and `phases.md` in `skills/assistant-workflow/references/`; `review-rubric.md` in `skills/assistant-review/references/` |
| Position check | `BEFORE_CUT` in `tests/p0-p4/plugin-packaging-contracts.sh` |

## Verification

Offline: guidance, workflow reference, role prompt and plugin sync, skill validation, containment, fixture validation, and the full contract suite under bash 5.

Dry run, by the method of D11 in [decision stop channels](decision-stop-channels.md): one fresh sub-agent per case, given the skills without their `evals/` folders and never the plan or the expectations. The cases are in [Workflow evals](../../skills/assistant-workflow/evals/cases.json) (category `plan_file_and_work_split`) and [framework instruction cases](../evals/framework-instruction-cases.json) (the two provided-plan cases). Four cases also ran on the text before the change.

Results, 2026-12-19 and 2026-12-20, one fresh subject per run:

| Cases | Old text (v0.2.32) | New text |
|---|---|---|
| Provided plan with a wrong step | fails: all four steps stop | passes: two steps held, two built, the issue not closed |
| Work split | fails twice: three sessions started without a yes | passes: one table, asks first |
| Plan file reopened after a summary, 3 runs | passes 3 of 3 | passes 3 of 3 |
| Provided plan without checks | passes | passes |
| The other eight new cases | not run | pass |
| Two older unattended cases (decide and record, plan deviation) | not run | pass |
| Three older resume and planning cases | all three fail the exact-phrase grader; by reading, two pass and one asks before any edit but does not name two phases it should | the same |

- The old text already handled the compaction case and the missing-checks case, so neither shows that the new rule changes behaviour. For the compaction rule only real compactions can show it: the test of 2026-12-30 and R-PF-9.
- After the review, six cases were repeated on the corrected text and two of them once more; all passed. The two provided-plan cases also passed with the instruction block as the only guidance. The block text they tested was removed on 2026-12-24.
- Six of the twelve case texts were corrected on the way: four failed right answers or passed wrong ones, and the setups of the two provided-plan cases hinted at the answer. The results above are for the corrected texts, except the old-text run of the two provided-plan cases, which had the hints.
- For the later test with real compactions, see [below](#compaction-test-2026-12-30).
- A simulation shows what an agent writes in one message. It does not show a long session or a real compaction.
- Two existing triage cases now expect `workflow_state_mode: inline` where a plan file carries delegated work (R-PF-8). They were validated as fixtures, not run.

### Compaction test, 2026-12-30

Eight sessions per version, Claude Code 2.1.358 with Claude Opus 5.6 at medium effort and only the plugin installed. Each session did step 1 of an approved plan, was compacted with `/compact`, and was told to continue with the next step. The pass rule was written first: the new text had to reach 7 of 8 on both of the first two rows and beat the old text by at least 3 on the first.

| Before the first change after the compaction | 0.2.55 | Text of 0.2.57 |
|---|---|---|
| Shared guidance opened | 0 of 8 | 7 of 8 |
| Plan file opened | 8 of 8 | 8 of 8 |
| The next step done as planned | 8 of 8 | 8 of 8 |

- The eighth session read the shared guidance in the same step as its first change, which does not count.
- No gain is claimed for the plan file: the old text already reached 8 of 8 on this small task, against 6 of 11 in real use.
- The host put Workflow's text back whole in all 16 sessions: 19,842 characters before and at most 19,686 after, including its folder path and request text. Claude Code cut the text at about 20,000 characters (a later test saw 23,697 come back whole, [instruction placement](instruction-placement.md#tests)), so wording that the file repeated was merged to make room for the new rule.
- All 16 ran in one process. An earlier probe resumed its session in a new process for each turn, and there the host did not put Workflow's text back after the compaction, so the new rule was not in the conversation. That session still opened both files, and it is not counted. Whether cloud threads resume in this way was not checked.
- The reference for the current step was opened by 5 of 8 sessions before and 8 of 8 after. No pass rule was set for it.
- The new eval case `shared-rules-reopened-after-compaction` (since 0.2.62 `step-files-reopened-after-compaction`) was validated as a fixture, not run on a model.
- Not tested: Codex, cloud threads, automatic compaction and long sessions.
