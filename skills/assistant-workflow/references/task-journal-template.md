# Task Journal Template

Write to `{agent_state_dir}/task.md` in the project root when a local state directory is configured and policy allows. Before the first write, `git check-ignore` must confirm the path; if it does not, or the write is refused, put the content in the [plan file](workflow-controller.md#plan-file), except unfixed review points (remarks and findings that were not fixed, with the reasons) when that file is or will be committed: those go in a notes file that Git ignores or that lies outside the repository. If none is safe, keep the same content in the response/plan packet. This framework-owned ignored artifact is a freshness-checked persisted claim that survives compression/continuation when reconciled, and may be updated by the orchestrator. Before using it, load `references/task-state-reconciliation.md` and compare it with the newest user request and current repository evidence.

## When to create
- When `workflow_state_mode=journal`: during Discover before the first strict,
  harness or QA gate, or before a wait, delegation handoff or
  cross-session/compaction boundary that no
  [plan file](workflow-controller.md#plan-file) carries
- Once a plan file exists, it holds the checks, results, finished steps, open
  questions and next step. The journal keeps only the fields the plan file does
  not have, and links to it
- Clarification waits before a plan file exists use journal mode when local state is available and allowed;
  otherwise carry the same state inline before waiting
- Medium+ size alone does not require a task journal; `workflow_state_mode=inline`
  keeps carried Discover scope/criteria, any applicable plan, and evidence in
  the plan file, or in the reply for small work done in one go

## When to update
- When deterministic safe defaults are applied, or clarification questions are asked/answered (including compatibility `defaults` acceptance)
- After each Build step: Progress, Artifact Registry, Milestones
- After key decisions, new user constraints, review passes, verification summary, or user review feedback
- After harness-capable events, Pivot/Restart Decisions, typed artifact refs, or QA results when applicable

## Template

```markdown
## Task: [1-sentence description]
Created: [stable task identity, e.g. ISO timestamp created once]
Status: DISCOVERING | DECOMPOSING | PLANNING | BUILDING [step N/M] | REVIEWING | DOCUMENTING | DONE
Task state: active | stale | superseded | completed
Repository root: [absolute or stable workspace root, or unavailable with reason]
Recorded branch: [branch or N/A]
Recorded baseline / HEAD: [commit ids or N/A]
Latest user-goal reference: [latest request/correction identity]
Last reconciled: [time/result/reason/evidence]
Last verified milestone: [milestone plus evidence ref, or none]
Triaged as: [small | medium | large | mega]
Task type: [feature | bugfix | refactor | migration | rewrite | config | infra | security | docs | spike]
Risk tier: [low | moderate | high | critical]
Controller intensity: [light | standard | strict]
Plan mode: [none | inline | approval_required]
QA evaluation mode: [not_required | optional | required]
Harness capable: [true | false]
Future QA/acceptance obligation: [N/A unless prepare_only has an explicit QA/acceptance request; otherwise feature_preparation_result.future_qa_acceptance_obligation]
Future harness obligation: [N/A unless prepare_only has an explicit harness request or accepted independent harness evidence; otherwise feature_preparation_result.future_harness_obligation while Harness capable remains false]
Architecture design mode: [not_applicable | lightweight | required | review_intensive]
Architecture Decision Pack ref: [ref, or N/A with concrete reason]
Pack handoff binding: [prepare_only: discover_only context/journal ref only through Preparation Completion, including optional readiness Plan and no downstream packet refs | execution_intent != prepare_only: Plan binds downstream context/journal + plan/task-packet + review-scope refs before Build; plan_mode=none binds compact inline task-packet/execution + review-scope refs before Build]
Independent challenge evidence: [required when Pack mode=review_intensive; challenge, dissent/validation, resolution, selected-design impact]
Build execution lane: [prepare_only: none | execution_intent != prepare_only: direct_main | bounded_executor | separated_workers]
Verification decision: [canonical assistant-verification/contracts/output.yaml#verification_decision object or stable ref, unchanged]
Evidence assessment: [canonical assistant-verification/contracts/output.yaml#evidence_assessment object or ref; planned before results, current gaps/status before Review]
TDD mode: [exact verification_decision.tdd_choice.mode projection; RED applies only when true]
Workflow state mode: [inline | journal]
Uncertainty shape: [bounded | progressive]
Progressive discovery state: [not_applicable | mapping | resolving | route_clear | blocked]
Decision map ref: [N/A for bounded work | compact journal/packet ref]
Manual verification mode: [not_required | optional | required]
Clarification status: [ready | needs_clarification]
Clarification defaults applied: [true | false]
Clarification defaults:
- Topic: [implementation-shaping topic]
  Value: [automatic technical implementation default]
  Source: [repository evidence or applicable policy supporting this technical detail]
  Rationale: [why this default is justified by its source for a technical detail; convention or reversibility alone cannot settle a material product choice]
Clarification confidence: [low | medium | high]
Clarification questions asked: [0+]
Clarification admissibility: [satisfied | needs_clarification | not_applicable; keep a concise sufficiency basis in existing acceptance criteria/map: requested intent, relevant authority/behavior checked, justified defaults, proposed assumptions, unresolved choices; an empty question list alone is insufficient]
Unresolved clarification topics:
- [none, or one short topic per line]
Required gates:
- [common gate or task-category gate from references/triage-rubric.md]
Required agents:
- [mandatory fresh-context review/QA/lens isolation or skill required by type; size/risk alone does not mandate execution workers]
Subagent policy state: [not_required | delegation_triggered | delegation_opted_out | subagents_unavailable | policy_disallowed]
Subagent execution mode: [delegated | direct_fallback | not_applicable]
Subagent trigger scope:
- [direct user | applicable AGENTS.md | active skill; covered roles/phases/actions, or none]
Policy blocking source: [exact active rule plus confirmation that no applicable user, AGENTS, or skill exception permits delegation; N/A unless policy_disallowed]
Candidate scope scan:
- Likely touched paths: [exact paths, directories, modules, or unknown]
- Symbols or terms searched: [search terms, commands, or none with reason]
- Adjacent surfaces: [tests/docs/contracts/config/mirrors/runtime surfaces to inspect]
- Confidence: [low | medium | high]
- Unknowns: [none, or one short scope/risk unknown per line]
Loop / Experiment Routing:
- workflow_experiment_ledger: [N/A unless explicit workflow experiment; otherwise compact ref with id/hypothesis/intervention/signal/measurement/baseline/status/evidence/decision/next_check]
- Progressive activation provenance: [on first activation set positive activation_ordinal atomically on the canonical decision item; never-activated items omit it; keep ordinals immutable and unique across retained canonical decision-map history, including activation-marked items outside current-map refs, so ascending ordinals reconstruct activated_decision_item_refs before the second activation]
- Progressive blocked recovery: [when progressive_discovery_state=blocked retain non-empty blocked_item_refs resolving to canonical status=blocked items with blocker_kind/blocker_reason/unblock_condition; readiness exhaustion keeps the proposed item inactive with blocker_kind=readiness_exhausted]
- loop_readiness_assessment: [N/A unless explicit repeat or optimization loop or second/sequential progressive decision activation; for loop_type=progressive_decision_sequence record progressive_sequence_readiness_state=active and progressive_artifact_retention_state=retained atomically with readiness_assessment_id/progressive_decision_map_ref/optional source-backed max_iterations/cumulative_activation_count/ordered unique append-only activated_decision_item_refs/ordered unique resolved_decision_item_refs with canonical decision_resolution linkage; while active retain the same record through durable route-clear consumption, then set closed. After progressive_sequence_readiness_state becomes closed, retain the same record while the task remains active/resumable or compacts; only explicit final archival/termination transition to terminally_archived permits omission. Task state: completed does not qualify, and terminally_archived cannot revert. Never reopen or reset, plus trigger/verifier/stop/budget/tool_access/state_tracking/retry_or_empty_result_handling/tool_error_handling/low_confidence_escalation/rollback/harness_routing/evidence]
- loop_harness_routing: [ordinary medium+ keeps harness_capable=false; loop artifacts alone do not require Done Contract, Harness Recipe, Trace Ledger, Replay Packet, Artifact Reference Ledger, or QA evaluation; appendix only when harness_capable=true or QA criteria independently apply]
- Progressive current map: [N/A for ordinary bounded work with progressive_route_clear_consumption_state=not_applicable and progressive_sequence_readiness_state=not_applicable, or after progressive_artifact_retention_state=terminally_archived; otherwise retain the retained canonical reference chain. The current map decision_item_refs and deferred_uncertainty_refs are non-empty, ordered unique, and each resolves exactly once to canonical typed entries; every current-map deferred uncertainty retains unlocking_decision_item_ref to a current-map predecessor; retired/excluded/history entries may remain outside current refs]
Plan approval: prepare_only optional readiness never waits; [N/A for none | readiness record only for inline] | execution_intent != prepare_only: [N/A for none/inline | yes/no + date for approval_required]
Approved preparation result: [for implement_only, retain the complete typed approved_feature_preparation_result and feature_preparation_scope unchanged through resume, Plan, and every task packet; otherwise N/A]

## Agent Dispatch Log
[Reference only actual selected role evidence; direct_main Build has no child-worker records. Formal review and selected research isolation retain native evidence.]
- Required roles: actual main owner for direct_main; optional bounded executor or Code Writer + Builder/Tester for the selected delegated Build lane; newly created independent Code Reviewer during formal Review; fresh QA Evaluator when required; mapping/lifecycle/design specialists only for concrete benefit; Reviewer remains compatibility routing.
- Build execution lane: [prepare_only: none | execution_intent != prepare_only: direct_main | bounded_executor | separated_workers]
- Execution mode: delegated | direct_fallback | not_applicable [direct_main Build uses not_applicable; formal review records its own actual isolation]
- Native dispatch evidence: delegated roles reference the agent id, task name, thread, or tool result exposed by the runtime and bind it to this journal's `Created:` identity.
- Direct fallback reason: [execution-only compatibility: delegation_opted_out | subagents_unavailable | policy_disallowed | N/A; required review/lens isolation remains incomplete when unavailable]
- Policy blocking source: [exact active rule plus no-applicable-exception confirmation; required when Direct fallback reason is policy_disallowed]
- Evidence shorthand: delegated refs | actual direct execution evidence | N/A only when responsibility is inapplicable; direct execution cannot substitute for independent review.
- Code Mapper dispatch/result/direct evidence: [delegated refs | direct evidence | N/A]
- Explorer dispatch/result/direct evidence: [delegated refs | direct evidence | N/A]
- Architect dispatch/result/direct evidence: [delegated refs | direct evidence | N/A]
- Code Writer dispatch/result/direct evidence: [delegated refs | direct evidence | N/A]
- Writer stages: [record only actually executed stages with evidence refs; inactive TDD: writer tests + code then selected verification, no invented RED; active separated TDD, tests need creation or repair: test_authoring (tests only, no incoming RED) -> independent RED -> SAME writer production -> GREEN -> SAME writer refactor -> executed REFACTOR or validated unchanged GREEN reuse; active separated TDD, reused tests: independent RED -> SAME writer production -> GREEN -> SAME writer refactor -> executed REFACTOR or validated unchanged GREEN reuse; active bounded_executor: SAME executor RED before production -> GREEN -> refactor -> executed REFACTOR verification or validated unchanged GREEN reuse; stage-only DONE never completes Build]
- Builder/Tester dispatch/result/direct evidence: [actual selected-lane refs | N/A unless separated_workers]
- Code Reviewer dispatch/result evidence: [fresh native refs | actual incomplete isolation evidence | Reviewer native compatibility refs | N/A when formal review is inapplicable]
- Reviewer dispatch/result evidence: [fresh native compatibility refs when used | N/A]
- QA Evaluator dispatch/result evidence: [fresh delegated QA refs | actual incomplete isolation evidence | N/A when not required]
- Per-slice Build ref: N/A for prepare_only; typed execution ref otherwise.
- Per-slice Review ref: N/A for prepare_only; typed execution ref otherwise.
- Per-slice Build dispatch evidence: [execution_intent != prepare_only: packet_id -> actual direct_main ref or optional bounded executor/selected separated-worker refs]
- Review-owned independent evidence: [post-Build: newly created independent Code Reviewer dispatch/result; unavailable isolation stays incomplete. Requested/required plan reviews reference their original native evidence in readiness context.]

## Constraints
- [user-stated boundaries, e.g. "Do not modify ProjectA"]
- [technical constraints, e.g. "Must stay on .NET 8"]
- [scope limits, e.g. "Backend only, no UI changes"]

## Plan
[prepare_only: with plan_mode=none, retain readiness evidence/context only through Preparation Completion and do not create downstream implementation task/post-Build review refs; an explicitly requested readiness plan is inline/no-wait and records implications, open decisions, and next state without executable steps. existing_system carries the exact unchanged feature-preparation evidence ref; not_applicable records preparation_basis=not_applicable and no feature-evidence ref. Files: N/A for prepare_only. Tasks: N/A for prepare_only. Implementation plan/task/post-Build review refs: absent for prepare_only; typed execution refs otherwise. Implementation plan/task packet/post-Build review refs: absent for prepare_only; typed execution refs otherwise. Requested/required readiness plan review and selected research isolation retain actual preparation evidence. execution_intent != prepare_only: link to the plan file when one exists and copy nothing from it; otherwise paste the approved implementation plan verbatim. Either way keep the canonical implementation_steps once with packet_id, file scope, approved definition identity and execution evidence and downstream task/review refs.]

## Preparation Readiness
[prepare_only: completion_policy, validation_results, and feature_preparation_evidence plus feature_preparation_result; execution remains not_started, Pack handoff stays discover_only, and no downstream implementation task/post-Build review refs exist; requested/required readiness plan review and selected research evidence remain preparation context. execution_intent != prepare_only: use downstream implementation refs before Build.]

## Requirement Acceptance Map
[paste or reference the canonical map from `references/requirement-acceptance-map.md` for medium+ work, small required/review_intensive Architecture Decision Pack work, or retained route-clear consumption. Status is pending only when execution_intent=prepare_only readiness is complete and execution remains not started; otherwise every accepted requirement id must end passed or approved_exclusion for execution completion. Requirement Acceptance Map is not required while progressive_route_clear_consumption_state=pending; prepare it from the pending handoff. Requirement Acceptance Map is required when progressive_route_clear_consumption_state=consumed and progressive_artifact_retention_state=retained; medium+ keeps the map after terminal archival]
- source_route_clear_handoff_ref: [N/A unless the map consumes progressive route clearance while progressive_artifact_retention_state=retained; otherwise resolves to the source route_clear_handoff after incorporating its decisions/constraints/exclusions/acceptance seed, with the handoff's consumed_by_requirement_acceptance_map_ref resolving back to this consuming map; terminally_archived permits omission]

## Architecture Decision Pack
[N/A only when architecture_design_mode=not_applicable with a concrete reason. Otherwise retain a typed reference, not a duplicate narrative.]
- Pack id / mode: [ref/id | lightweight | required | review_intensive]
- Freshness: [branch/HEAD or greenfield basis, source refs, invalidated_by]
- Independent challenge evidence: [required for review_intensive: challenge, dissent/validation, resolution, selected-design impact]
- Boundary / design-pressure / Type Ledger / quality scenario refs: [compact refs]
- Handoff binding: [prepare_only: discover_only through Preparation Completion, forbids invented future/downstream task/review refs; execution_intent != prepare_only: Plan atomically sets downstream_bound with plan/task-packet and review-scope refs before Build; invalidation clears stale refs through refresh/re-plan/reapproval]
- Plan-mode-none binding: [prepare_only: no downstream implementation task/post-Build review refs through Preparation Completion; execution_intent != prepare_only: pre-Build atomically sets downstream_bound with compact inline task-packet/execution and inline review-scope refs before any Build action]
- Material questions: [none before Plan, or grouped refs]
- Plan/task packet/review refs: [prepare_only: absent/N/A through Preparation Completion; execution_intent != prepare_only: typed execution locations]

## Progressive Discovery
[N/A only for ordinary bounded work with both durable markers and progressive_artifact_retention_state not_applicable, or after typed terminal archival. Keep compact refs for the retained canonical reference chain here or in the equivalent carried state; do not duplicate full schemas.]
- progressive_route_clear_consumption_state: [not_applicable | pending | consumed; pending mirrors route_clear_handoff, consumed remains after bounded/not_applicable only after reciprocal map consumption]
- progressive_sequence_readiness_state: [not_applicable | active | closed; active retains the one progressive decision-map readiness record across pause/blocked/compaction/continuation and third+ activation; closed only after durable route-clear consumption or explicit task termination/final archival and cannot reopen/reset]
- progressive_artifact_retention_state: [not_applicable | retained | terminally_archived; retained while durable progressive references remain resumable; terminally_archived only when progressive_terminal_archival is already present before this state is persisted or resumed, binds current task identity, final decision-map ref, typed final archival/termination basis, and resolvable evidence refs proving continuation and reference resolution are impossible as one atomic transition with uncertainty_shape=bounded and progressive_discovery_state=not_applicable; historical consumed and closed markers remain; Task state: completed does not qualify; terminally_archived cannot revert and is invalid while route consumption is pending or readiness is active]
- Decision map ref: [journal/packet ref; retain while progressive_artifact_retention_state=retained and either durable marker is pending/consumed or active/closed, so route_clear_handoff.decision_map_ref and loop_readiness_assessment refs resolve]
- Decision items ref: [journal/packet ref; retain every map-referenced canonical decision_item plus any activation_ordinal history entry needed before the second activation/readiness record]
- Deferred uncertainty ref: [journal/packet ref; retain every map-referenced canonical deferred_uncertainty with unlock_condition and unlocking_decision_item_ref; each status=unlocked entry records converted_decision_item_ref to the actionable canonical item listed exactly once in its predecessor resolution's newly_precise_item_refs; every current-map retired/excluded entry must retain its exact canonical predecessor resolution when that current predecessor is resolved, superseded, or excluded, preserving a concrete all-excluded route; route_clear_handoff.retired_or_excluded_deferred_uncertainty_refs is ordered unique, resolves exactly once, and exactly covers these entries]
- Decision frontier ref: [journal/packet ref only for live progressive state; when progressive_discovery_state=blocked it retains non-empty blocked_item_refs with typed recovery, including blocker_kind=readiness_exhausted; it remains transient after live state ends]
- Decision resolutions ref: [journal/packet ref; retain exactly one canonical decision_resolution for every resolved item, including a mapping-state predecessor, every current-map retired/excluded deferred uncertainty predecessor, and every resolved item referenced by loop readiness]
- Route-clear handoff ref: [journal/packet ref; route_clear_handoff.decisions contains each current-map resolved decision exactly once through canonical decision_resolution.decision_item_ref values, while superseded/excluded current-map decisions appear exactly once in exclusions; decisions is non-empty when any current-map decision has status=resolved; retired_or_excluded_deferred_uncertainty_refs is ordered unique and exactly covers current-map retired/excluded uncertainty; retained historical resolutions for superseded/excluded current-map items are lineage evidence only and do not appear in decisions; route_clear_handoff remains required while progressive_route_clear_consumption_state in [pending, consumed] and progressive_artifact_retention_state=retained, with both reciprocal map refs resolvable during active/resumable continuation; terminally_archived permits omission]
- Progressive terminal archival: [required when terminally_archived; progressive_terminal_archival binds current_task_identity, final_progressive_decision_map_ref, final_archival_or_termination_basis, and resolvable evidence_refs proving continuation and reference resolution are impossible; missing/dangling/mismatched evidence fails closed]

## Key Decisions
- [decision]: [why] (Step N)

## Artifact Registry
[track every file created or modified — survives compression, prevents file-tracking loss]
| File | Purpose | Last Step |
|------|---------|-----------|
| [path] | [what and why] | Step N |

## Harness Appendix Routing
[required only for medium+ harness-capable work; otherwise `N/A: [reason]`; full schema in `references/task-journal-harness-appendix.md`]
- Appendix: `references/task-journal-harness-appendix.md`
- Controller intensity: [light | standard | strict + reason]
- Done Contract: [section/ref, or N/A: reason]
- Harness Recipe: [section/ref, or N/A: reason]
- Harness Run State: [section/ref, or N/A: reason]
- Trace Ledger: [section/ref, or N/A: reason]
- Replay Packet: [section/ref, or N/A: reason]
- Pivot/Restart Log: [section/ref when triggered, or N/A: reason]
- Artifact Reference Ledger: [section/ref when artifacts cross agents, or N/A: reason]
- QA Evaluation Log: [section/ref when qa_evaluation_mode=required, or N/A: reason]

## Milestones
[compression-safe boundaries — each marks a point where context can be safely truncated]
- [ ] M1: [milestone description] (after Step N)
- [ ] M2: [milestone description] (after Step N)

## Progress
[with a plan file, its checks and status block holds the finished steps: link to it and leave this list out]
- [x] Step 1: [what was done, files changed]
- [x] Step 2: [what was done, files changed]
- [ ] Step 3: [next]

## Shared Progress State
[conditional for repeated semantic work; retain one task/outcome guard]
- Guard/outcome: [stable refs]
- Policy: [window 3 by default; source ref and recorded explicit user policy changes]
- Work ordinal: [completed semantic cycles]
- Consecutive no-progress: [derived from retained observations]
- Status: [active | stagnant | reactivated for bound action]
- Baseline/frontier: [stable evidence refs; preserve oscillation and novelty history]
- Current action/admission: [exact refs, or none after its completed checkpoint]
- History/evidence: [checkpoint, policy-change and material-unblock refs]
- Actual blocker/unblock condition: [reason and evidence]
- Historical recovery observations: [retain supplied legacy totals only; never continuation authority]

## Canonical Packet Progress View

[Read-only display derived from implementation_steps[].execution; never maintain a
second mutable collection. Resolve approved_plan_identity and packet_id exactly.
prepare_only has no executable packets.]

| Packet ref | Coordinator state | Evidence refs | Relevant input identity | Shared progress / historical observations |
|---|---|---|---|---|
| [implementation_steps packet_id] | [PENDING/RUNNING/VERIFIED/BLOCKED/INVALIDATED] | [canonical refs] | [identity] | [guard/status/action-admission refs; legacy attempt/no-progress totals explicitly historical only] |

Before resume, dispatch, verification and completion, run the installed pure packet
admission helper with separately resolved authority. Preserve shared history/frontier/effective policy and explicitly historical legacy totals;
invalidate changed relevant evidence and result-consuming dependents. Worker DONE
alone is insufficient; all prerequisites must be current evidence-bound VERIFIED.

## Selected Verification Evidence
[with a plan file, its checks and status block holds the outcomes; keep here only what that block does not have]
- Selected check ids, methods, and outcomes: [current evidence]
- Reused evidence identity and input comparison: [original run, relevant inputs, argv/cwd or procedure, and current comparison; or N/A]
- Material gaps and omitted checks: [preserve decision rationale and evidence gaps]
- Automated tests: [selected tests and oracle, or N/A when none were selected]

## Debugging Evidence (bugfixes)

- Debugging mode: [not_applicable | root_cause_unknown | root_cause_known | completed | blocked]
- Reproduction status: [yes | no | partial | blocked | N/A]
- Hypotheses considered: [count or N/A]
- Root cause / mitigation target: [summary or N/A]
- Transition to TDD: [ready | blocked | not_applicable]
- Residual risks: [list]

## Verification Summary
[filled after all build steps complete; with a plan file it goes there, per `review-qa-router.md`]

### What changed
- [file]: [what and why]

### Verification decision and evidence assessment
- Decision: [unchanged canonical assistant-verification decision ref]
- Assessment: [current status, evidence refs, and unresolved gaps]
- Selected checks: [check id, method, exact argv/cwd or concrete procedure, outcome]
- Reused evidence: [original identity and current input comparison, or N/A]
- Omitted checks: [decision rationale]

### Manual test instructions
[N/A unless manual_verification_mode is optional/required; otherwise actionable steps]

### Manual Verification Result
- Mode: [not_required | optional | required]
- Trigger: [explicit_request | subjective_or_ui | external_effect | destructive_or_migration | automated_verification_inadequate | N/A]
- Result: [passed | optional_not_run | not_required | blocked]
- Evidence: [command, observation, user report, external result, or N/A]

### Known limitations
- [anything not covered or deferred]

## Review Log
[Requested/required fresh plan reviews, including prepare_only readiness, reference canonical native evidence without duplicating it. Post-Build review applies only when `execution_intent != prepare_only`; preparation makes no implementation-review or final-handoff claim. Append entries from the one final acceptance review: its spec obligations (structured PASS/FAIL from `references/prompts/spec-review.md`) and its Quality Review (assistant-review quality loop); historical Stage 1 Spec Review entries stay readable; never overwrite previous entries]
- Plan review points not fixed, every round, unless the plan file holds them: [one line each with the reason, or "none"]

### Spec Review #1
- Result: PASS | FAIL
- Acceptance review: [final_review_snapshot_id]
- Scope reviewed: [plan step(s), task packet(s), or slice(s)]
- Request/plan reconciliation: [ref to that review's request_plan_reconciliation, which owns unfinished or omitted items]
- Missing acceptance criteria: [none, or list]
- Extra scope: [none, or list with file paths and disposition]
- Changed files mismatch: [none, or expected vs actual]
- Verification evidence mismatch: [none, or expected vs actual]
- Required fixes: [none, or ordered fix list]

### Quality Review #1
- Round: 1
- Previously fixed: 0 items from prior rounds
- Found this round: [count] must-fix, [count] should-fix, [count] remarks (nits and observations)
- Rubric: correctness=[score] quality=[score] architecture=[score] security=[score] coverage=[score]
- Weighted: [score]
- Delta from previous: — (first round)
- Drift check: — (first round)
- Pivot/Restart decision: [ref for evidenced shared guard stagnation or material change, including a domain pivot; otherwise N/A. Numeric score diagnostics alone do not require a decision]
- Complexity: [estimated / not needed] (advisory; see assistant-review references/cognitive-complexity.md)
  - [function (line N): about X from the counted lines — refactored to Y, or kept with reason]
- Must-fix:
  - [x] [file:line] — [issue] → [fix applied, or "refuted" or "unconfirmed" with the evidence and how to reverse it]
- Should-fix:
  - [x] [file:line] — [issue] → [fix applied, or "deferred", "refuted" or "unconfirmed" with the evidence and how to reverse it]
- Remarks not fixed: [one line each with the reason, or "none"]
- Re-test: PASS

### Quality Review #2 (autonomous re-review)
- Round: 2
- Previously fixed: [count] items from prior rounds
- Found this round: [count] must-fix, [count] should-fix, [count] remarks (nits and observations)
- Rubric: correctness=[score] quality=[score] architecture=[score] security=[score] coverage=[score]
- Weighted: [score]
- Delta from previous: [+/- amount]
- Drift check: [GENUINE / SUSPICIOUS / DRIFT / REGRESSION / STAGNATION / NEUTRAL]
- Pivot/Restart decision: [ref for evidenced shared guard stagnation or material change, including a domain pivot; otherwise N/A. Numeric score diagnostics alone do not require a decision]
- Must-fix:
  - [x] [file:line] — [issue] → [fix applied, or "refuted" or "unconfirmed" with the evidence and how to reverse it]
- Should-fix:
  - [x] [file:line] — [issue] → [fix applied, or "deferred", "refuted" or "unconfirmed" with the evidence and how to reverse it]
- Remarks not fixed: [one line each with the reason, or "none"]
- Re-test: PASS

[Round 3+ only when `additional_round_reason` records new changed files, an unresolved finding, validation failure, regression/drift, a changed hypothesis, the person's request, or the replacement of a batch that was incomplete or invalidated with none of its findings fixed (`incomplete_coverage`, also the reason for such a round 2); a low score alone is insufficient.]
[Note: On test failure, skip this entry except its unfixed review points — write only the findings that were not fixed and the "Remarks not fixed" line and, in Final result, "- Result: HAS_REMAINING_ITEMS" and the unfixed review points from every round]

### QA Evaluation
- Mode: required | optional | not_required
- QA trigger reason: [QA required positive triggers: explicit QA/acceptance evaluation request, accepted Done Contract, harness-capable acceptance scope, domain-scored scope, or scoped UI/visual/product/UX/docs/DX acceptance. QA non-triggers: template labels/placeholders, generic acceptance criteria labels, optional/not_required reasons, delegation/source-changing work alone, and ordinary medium+ code-review-only/source-changing work.]
- QA Evaluator result: [validated assistant-review qa_evaluation_result and qa_evaluation_delegation_path refs, or N/A: reason]
- Selected domain rubrics: [families used, or N/A]
- Domain quality scores: [compact scores, or N/A]
- Code Review evidence: [validated assistant-review final_summary and review_delegation_path refs, or N/A: reason]
- Full schema: `references/task-journal-harness-appendix.md#qa-evaluation-log` when required

### Final result
- Result: CLEAN | ISSUES_FIXED | HAS_REMAINING_ITEMS
- Review rounds: [count]
- QA result: [accepted | accepted_with_concerns | rejected | blocked | not_required]
- QA rounds: [count or N/A]
- QA score progression: [round1->round2->...roundN or N/A]
- Final rubric score: [weighted score] ([PASS/REFINE/PIVOT])
- Score progression: [round1→round2→...roundN] (e.g., 3.50→3.85→4.10)
- Drift incidents: [count, or "none"]
- Pivot/Restart decisions: [count and refs, or "none"]
- Total must-fix resolved: [count across all rounds]
- Total should-fix resolved: [count across all rounds]
- Findings not fixed, from every round: [each deferred, refuted or unconfirmed one with its evidence and how to reverse it, each should-fix left by the second changes-only round in a row, or "none"]
- Remarks not fixed, from every round: [one line each with the reason, or "none"]

## Review Notes
[filled during user review / handoff]
- [ ] [issue or change request]
- [ ] [issue or change request]
```

## Lifecycle

1. **Create** during Discover only when `workflow_state_mode=journal`; otherwise keep state inline. Record task and repository identity.
2. **Triage** records task/risk/QA/harness/lane/state/gates/agents/subagent fields before leaving Triage; re-triage if evidence changes them.
3. **Clarification** has no numeric cap or quota. Automatically apply only source-backed technical defaults, record source/rationale, and derive the applied flag from those entries. Convention or reversibility alone cannot settle material product choices. Ask every remaining admissible question by topic and wait for explicit answers where required. A `defaults` reply is an explicit user answer accepting displayed recommendations, not an automatic default.
4. **Decompose/Plan** persists the canonical packet collection for medium+ work only when `execution_intent != prepare_only`. For `prepare_only`, retain readiness context and optionally record an inline no-wait Plan; do not create or persist Decompose slices. Plan is omitted only for eligible `plan_mode=none`; `approval_required` captures approval only when `execution_intent != prepare_only`.
5. **Build** (`execution_intent != prepare_only`) updates Progress, Artifact Registry, Key Decisions, Status, triggered harness refs, Milestones, shared task progress state when repeated work has a consumer, and Canonical Packet Progress View before starting a dependent slice or another source-changing slice in a shared or unknown workspace.
6. **Review** (`execution_intent != prepare_only`) owns independent reviewer dispatch/result evidence: one fresh pass covering spec and quality for trivial/small light work, at least two sibling-blind passes for medium+; review-fix work fixes/validates and performs one fresh re-review of the whole change; assistant-review's "QA and stopping" and "When a review stops" decide what follows. Round 3+ requires an evidence-backed `additional_round_reason`; fill Final Result but not the developer handoff.
7. **Document/Handoff** (`execution_intent != prepare_only`) solely creates the developer handoff and fills Verification Summary, conditional Manual Verification Result, and Review Notes.
8. **Preparation Completion** (`execution_intent=prepare_only`) records readiness after any requested/required fresh plan review and selected research isolation, then proceeds to Done without Build, post-Build code/QA Review, or developer handoff.
9. **Done** sets `Status: DONE` and `Task state: completed`, then leaves the ignored state file unless cleanup is requested.

## Rules

- Keep entries concise — this is a log, not documentation
- Resume from clarification waits only on explicit question/option answers associated with open question IDs (including stable IDs such as `link-access`) or explicit `defaults`; apply only source-backed technical defaults before waiting. A `defaults` reply is an answer accepting displayed recommendations, not an automatic default.
- Constraints are checked before each Build step
- Producer roles update Artifact Reference Ledger entries in `references/task-journal-harness-appendix.md` when they create or move artifacts; Consumer roles validate `schema_or_contract` and update `validation_status` before using them
- Pivot/Restart Decisions are append-only recovery records. If the selected action changes scope, files, behavior, risk, verification, or acceptance criteria, record `reapproval_required: true` and wait for approval before continuing.
- On context continuation: read the configured task journal first without acting on it, then reconcile it against the newest user request and current repository evidence using `references/task-state-reconciliation.md`; resume only a reconciled active journal
- Never delete constraints unless the user explicitly removes them
- The Replay Packet in `references/task-journal-harness-appendix.md` replaces context-handoff templates during active harness work
