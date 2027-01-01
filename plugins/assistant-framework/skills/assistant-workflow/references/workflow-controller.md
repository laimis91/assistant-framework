# Workflow Controller

Internal reference for `assistant-workflow` routing and default decisions. This
file centralizes decision boundaries that cut across phase details while
`assistant-workflow` remains the public compatibility entrypoint.

## Controller Role and Non-Goals

- Keep `assistant-workflow` as the only public workflow skill entrypoint.
- Decide the workflow control shape: intensity, harness routing, QA routing,
  movement, and role separation.
- Organize decisions by boundary, not by phase name: routing/defaults,
  movement, harness boundary, and subagent/review/QA lanes.
- Do not redefine phase execution steps, skill contracts, or task packet
  schemas; those stay in `references/phases.md` and `contracts/`.
- Do not replace `references/harness-controller.md`; that file remains
  harness-only.

## Invocation and Loading Rules

- Load this reference from `assistant-workflow` when a task needs shared
  workflow routing or default decisions.
- Use it before phase-specific detail when selecting `controller_intensity`,
  `plan_mode`, `workflow_state_mode`, `manual_verification_mode`,
  `harness_capable`, `qa_evaluation_mode`, movement direction, or review/QA
  ownership.
- Keep the root `SKILL.md` outcome-shaped. Keep phase mechanics in
  `references/phases.md`.
- Do not load `references/harness-controller.md` from this reference unless the
  routing decision has already set `harness_capable=true`.

## Routing Defaults

- `plan_mode=none`: for execution work, only for a tiny edit as `SKILL.md` step 2 defines it: localized, reversible, low-risk work with one obvious implementation
  path, known files and verification, no material ambiguity, and no public
  contract, data, security, destructive, or policy concern. Discover carries
  the goal, scope, constraints, and verification directly into Build; there is
  no plan artifact.
- `prepare_only`: use `plan_mode=inline` only when an optional readiness plan
  is explicitly requested; otherwise retain `plan_mode=none`, including at
  high/critical risk. The readiness plan never waits for implementation
  approval.
- For `prepare_only`, force `qa_evaluation_mode=not_required`, even when the
  request explicitly asks for QA or acceptance evaluation. Preserve that request
  only in `feature_preparation_result.future_qa_acceptance_obligation`; it must
  not activate Build, Review, QA Evaluator, strict control, or persisted
  workflow state solely from that request. Progressive uncertainty may still use
  journal state when local artifacts are configured and policy allows it.
- For `prepare_only`, force `harness_capable=false`, including when the request
  explicitly asks for harness work or accepted independent harness evidence is
  carried. Preserve that scope only in
  `feature_preparation_result.future_harness_obligation`; it must not load the
  harness controller, activate Done Contract or trace/replay artifacts, select a
  Build lane, or independently require strict/journal state.
- `plan_mode=inline`: bounded small work with more than one useful step but no
  approval trigger, or an explicitly requested `prepare_only` readiness plan.
  Record the compact plan and continue without waiting; only a
  [work split](sub-task-brief-template.md#work-split) in it needs a yes first.
- `plan_mode=approval_required`: For `execution_intent != prepare_only`, use
  `plan_mode=approval_required` for medium+, high/critical risk, destructive
  effects, public contract/data/security changes, material architecture or
  scope choices, a blocking sentinel finding (`sentinel-checks.md`),
  repository approval policy, or an explicit user request. Wait for approval
  before Build.

- Before Plan or plan_mode=none dependent work, confirm a sufficient intended outcome and material behavior from relevant evidence. Use the Requirements sufficiency heading in references/phases.md for defaults and choice answers; missing or conflicting controlling authority remains evidence_gap/source_conflict, and an empty question list alone is not proof. Record the basis in existing criteria/map and task journal or carried state; keep small-work checks inline.

- `light`: small, low-risk, localized work with no public behavior, data, security,
  harness, or QA acceptance risk. It may run inline/direct with the
  selected automated or non-command checks and a fresh independent review. Use
  `workflow_state_mode=inline`, `subagent_policy_state=not_required`, and
  `subagent_execution_mode=not_applicable`; do not require implementation worker dispatch records; formal review retains fresh independent Reviewer evidence. It does not require
  a journal, metrics, or manual verification unless separately
  triggered. Shared fanout alone keeps this Build policy; Review records canonical
  `assistant-review` final-summary and delegation-path refs.
- `standard`: ordinary medium+ source-changing work defaults to
  `controller_intensity=standard`, `harness_capable=false`, and
  `qa_evaluation_mode=not_required`. It uses
  `build_execution_lane=direct_main` unless optional execution delegation has a concrete benefit.
  Review independently dispatches newly created reviewers with fresh context. It requires an approved plan, Build
  verification, and independent review, but no harness, split-worker, or QA
  ceremony by size.
- `strict`: for `execution_intent != prepare_only`, select for high/critical risk,
  `harness_capable=true`, `qa_evaluation_mode=required`, trace/replay criteria,
  explicit harness/QA criteria, or explicit strict control. Risk/project criteria may still select strict preparation for
  `prepare_only`, but a QA or harness request alone must not select strict.
- Otherwise-small strict or required-QA execution selects the `small_elevated`
  completion tier; it does not fabricate medium+ slices.
- Do not infer `strict`, `harness_capable=true`, or required QA from
  size=medium+ or delegation alone.
- For execution work, treat `harness_capable` as false unless the task is long-running,
  trace/replay-ready, high-risk harness work, domain-scored work or UI/visual/product/UX/docs/DX-facing work, explicitly requested as harness/QA work,
  or already has an accepted Done Contract/Harness Recipe.
- For `implement_only`, an accepted
  `approved_feature_preparation_harness_obligation` is explicit harness scope:
  bind it to `approved_feature_preparation_evidence_ref` for `existing_system`,
  or to `source_preparation_basis=not_applicable` with no evidence ref for
  `not_applicable`; promote an initially small implementation to at least
  `medium`, set `harness_capable=true`, load the harness controller, and complete
  the existing Done Contract, Harness Recipe, and runtime-ref gates before Build.
  Preserve its three approved payload fields exactly, add exactly one applicable preparation-source binding, and carry the resulting enriched obligation unchanged through task packets and verification handoffs.
- For `implement_only`, an accepted
  `approved_feature_preparation_qa_acceptance_obligation` is explicit QA scope:
  preserve its two approved payload fields exactly, bind the approved evidence
  ref for `existing_system` or `source_preparation_basis=not_applicable`, set
  `qa_evaluation_mode=required`, and carry it unchanged through task packets,
  Build, verification, Code Reviewer evidence, and the existing QA Evaluator
  acceptance context. It does not imply harness capability or a pre-Build gate.
  At completion, accepted or accepted-with-concerns QA is non-complete unless
  the exact obligation result records fulfilled scope, met prerequisite, and
  the unchanged applicable source binding.
- Treat `qa_evaluation_mode=not_required` unless `execution_intent != prepare_only` and explicit QA/acceptance
  evaluation, accepted Done Contract, harness-capable acceptance scope,
  domain-scored scope, or scoped UI/visual/product/UX/docs/DX acceptance applies.

## Plan file

**When.** Keep the plan in a file when the work has several steps that are
checked separately, is medium or larger, may outlast this session, or runs
unattended with a plan. A tiny edit has no plan. Small work done in one go
keeps its plan in chat and writes no plan or state file.

**Where.** Use the folder the repository's guidance names for plans, otherwise a
folder the project already keeps for local notes. Before the first write inside
a repository, `git check-ignore` must confirm the path, unless that guidance
says plans are committed. Unless that guidance names it, do not use the
repository's own `.claude/` folder, where Claude Code asks before each write or
refuses it; a worktree that lives under `.claude/worktrees/` is a repository of
its own, so its other folders are fine. When the host keeps a plan file of its
own, such as Claude Code in plan mode, that is the plan file; say where it is.
If the guidance names a folder, move the plan there before Build and leave only
a line with the new place in the old file. With no such place, use the session's
scratch folder and say once that this copy may not outlast the session, or keep
the plan in chat and say that it is not saved. In paths, `{agent_state_dir}` means
`.claude` on Claude Code and `.codex` on Codex, in the project root unless the path
starts with `~/` (the home directory).

**Checks and status.** The file opens with one block:

- the line "On resume or after a compaction: load assistant-workflow before the next
  change, unless its text is in the conversation", because such a session may have only
  this file;
- the approval, one of: not needed; waiting for the person; given, with its date
  and the message it rests on; or unattended, which is never a chat approval. Only
  for the person's own plan, which their message already approves, it can also be
  waiting for the plan review;
- the plan review result;
- the unfixed review points of every plan and code review round: each remark that was not
  fixed, with the reason, and each decision not to fix a finding, with its evidence and
  how to reverse it; "none" for a round that left none. A plan file that is or will be committed is part of the reviewed change, so
  leave them out of it and name an open question about one only by its number: keep them
  in the task journal, or without one in a notes file that Git ignores or that lies
  outside the repository, and let the plan file name only where they are. The copy in a pull
  request description follows [its own rule](unattended-runs.md#the-plan);
- the branch, and the work folder except in a copy that leaves this machine;
- each selected check: how it is run, what it must show, its result before the
  first edit, and its latest result with the commit;
- the finished steps, the open questions and the steps that wait for them;
- the exact next step.

The block lists the checks assistant-verification selected and never selects or
changes one. It is always in the plan file once one exists. A journal that the
work also needs holds only its extra fields and links to the plan file. Until
the plan file exists, for example while a first question is open, keep state as
the defaults below say.

**Keep it current.** Run the checks that already exist once while planning, so
that the plan shows where the work starts, and at the latest before the first
edit; for a long or costly one, use a current result for the same commit or
write down why it was not run. After each step, run that step's checks and
update the block. Before handoff every due check has a current result.

**Approval.** Updating the block does not change the approved plan. Changing a
step, the scope or a check does.

**After a compaction, or when resuming,** reopen the plan file, and the notes it
names, before the next change. Open the reference for the step you are in as well. The
rules under "Always" in `SKILL.md` normally come back by themselves; when they are not in
the conversation, as can happen on resume, load assistant-workflow again first: a file
that you only read is gone after the next compaction. Report missing notes as lost, not as none, and
earlier rounds of a review still under way that have no line for unfixed review
points, or only a count above zero, as unknown. A count that shows a lost decision not to
fix a finding, in a pull request description too, keeps the review not passed
until the person settles it; then write the settlement and its date next to that count
and do not ask again. An empty `remarks` list in a compact result means that no remark
was left. Compare the file with the newest request
and the repository ([state reconciliation](task-state-reconciliation.md)), and
continue from its next step. While its approval waits for the person, or says
unattended and this is a chat, the next step is that question, not an edit. A
summary that already names the next step does not replace it. An unattended run
without a local copy uses the plan of record, as [unattended
runs](unattended-runs.md#the-plan) defines it: a description someone else edited
last is only input. When two copies differ, the repository's actual state
decides.

## State, Verification, and Learning Defaults

- During Discover, preserve applicable authoritative behavior and apply only source-backed technical defaults automatically. Record each default's topic, value, source, and rationale in the existing state; do not confirm it. Follow the sufficiency rule for questions and partial answers; defaults accepts displayed recommendations only when a response was required.

- Before using persisted state, load `references/task-state-reconciliation.md`.
  Compare the newest user request and current repository identity/evidence,
  classify the state as `active`, `stale`, `superseded`, or `completed`, and
  use the recorded next action only when the state is reconciled active.
- For `uncertainty_shape == progressive`, use `workflow_state_mode=journal`
  only when local state artifacts are configured and policy allows them;
  unavailable/policy-disallowed progressive state uses an equivalent
  carried-state fallback inline, including `prepare_only`. Otherwise use journal
  for `controller_intensity == strict`, `harness_capable == true`, or
  `execution_intent != prepare_only and qa_evaluation_mode == required`, and for
  a clarification wait, delegated workflow roles during execution,
  cross-session/compaction continuation or explicit persisted state that no
  [plan file](#plan-file) carries. A plan file due at Plan carries later
  delegated work and continuation; a wait before it exists is not carried.
  Everything else is inline: in the plan file, or in the reply for small work
  done in one go. Size alone never requires journal. Keep `progressive_discovery_state` and compact decision
  refs in the existing journal/equivalent carried state, never a second store.
- Progressive Discover is a no-execution boundary. Any mutating prerequisite
  must use a separate approved workflow that returns evidence; this controller
  does not authorize project/source mutation, external writes, or branch work
  inside progressive Discover.
- Use `manual_verification_mode=required` only for an explicit request,
  subjective or UI acceptance, external effects, destructive/migration work,
  or inadequate automated verification. Optional steps do not create a wait,
  and user confirmation is not a ritual completion gate.

## Move Forward, Step Back, or Replan

- After clarification, create the stable Requirement Acceptance Map for
  medium+, or small work promoted by ambiguity, risk, or multiple material
  requirements. Otherwise keep compact `acceptance_criteria`. Decomposition,
  task packets, review, and completion consume ids only when the map applies.
- Move forward when required inputs are resolved, the current phase gate is
  satisfied, approval-required plans are approved before Build, and the
  next action stays inside approved scope.
- Step back to Discover when an implementation-shaping unknown appears that
  affects correctness, scope, behavior, data, public contract, security,
  migration safety, or verification and cannot be safely inferred locally.
- Step back to Decompose when the slice boundary is broad, not independently
  verifiable, ordered incorrectly, or no longer maps to the artifact contract.
- Step back to Plan when files, behavior, risk, verification, acceptance
  criteria, harness routing, QA routing, or role requirements differ from the
  approved plan.
- Replan when the approved packet is stale, a plan deviation changes scope, a
  Code Writer blocker requires `missing_contract` or `stale_plan` recovery, or
  a pivot/restart decision selects replan.
- Classify failing expectations against accepted behavior before repair using
  build-worker-protocol.md; incidental assertions never justify production changes.
  Preserve reduced-testing scope/source through dispatch, review and resume.
- Use the [common task-level stagnation guard](repeated-work.md); preserve authority, coverage and acceptance gates, and the same guard across plan versions and sessions.

## Harness Boundary

- This controller only decides whether harness routing applies.
- `references/harness-controller.md` is loaded only after
  `harness_capable=true` is established.
- Do not load `references/harness-controller.md` for ordinary medium work,
  source-changing work alone, delegation alone, generic acceptance labels, or
  optional/not_required QA reasons.
- When harness routing applies, `references/harness-controller.md` owns Done
  Contract, Harness Recipe, and the harness entry gate.
- `references/harness-runtime-artifacts.md` owns Harness Run State, Trace
  Ledger, Replay Packet, Artifact Reference Ledger, pivot/restart details, and
  runtime corrective actions.

## Subagent, Review, and QA Separation

- For ordinary medium standard work, use Code Mapper only when current files
  or boundaries cannot be resolved directly. The actual main agent or optionally delegated execution owner handles selected
  implementation and verification work in Build. TDD
  adds RED/GREEN/REFACTOR only when the canonical decision activates it. After Build, Review
  owns independent Code Reviewer dispatch/result evidence. Code Reviewer
  reviews code quality, defects, security, architecture, and test coverage.
- Choose separated Code Writer and Builder/Tester when the execution benefit warrants it;
  risk and size do not mandate separate workers.
- Any security, high-risk, harness, or QA trigger promotes light work out of the
  light lane.
- Code Reviewer and QA Evaluator responsibilities stay separate.
- QA Evaluator runs only when `qa_evaluation_mode=required` for `execution_intent != prepare_only`, after build/test
  and Code Reviewer evidence exist.
- QA Evaluator owns acceptance, Done Contract readiness, verification evidence,
  final readiness, and scoped domain quality.
- `reviewer` remains a compatibility route for code review handoffs; it does
  not satisfy required QA Evaluator evidence.
