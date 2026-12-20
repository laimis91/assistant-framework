# Plan Templates

Match tiers to `plan_mode` and size. `plan_mode=none` loads no template and creates no plan.

`tools/skills/sync-workflow-references.py` generates `references/plans/` views from this authoritative fallback.

Keep compact harness refs; harness-capable work loads `references/plan-harness-appendix.md`, otherwise record `N/A: [reason]`.

For `execution_intent=prepare_only`, an explicitly requested readiness Plan is inline and never waits. It omits Artifact Contracts, executable task packets, slice manifests, and implementation tests. Omit implementation handoffs. Requested/required readiness plans retain fresh independent review and fresh review after fixes; a review PASS grants no implementation approval. Selected research lenses/peer retain isolation. Record readiness implications, open decisions and next implementation state. `existing_system` retains the unchanged feature-preparation evidence ref; `not_applicable` records `preparation_basis=not_applicable` without that ref.

## Small Tasks — Inline Plan (`plan_mode=inline`, `execution_intent != prepare_only`)

Include this directly; no separate document:

```markdown
**Goal:** [1 sentence]
**Authoritative packet fields:**
- execution_intent: [implement_only | end_to_end]
- feature_preparation_scope: [not_applicable | existing_system]
- approved_feature_preparation_result: [required exact complete typed approved_feature_preparation_result unchanged when execution_intent=implement_only; otherwise N/A]
**Artifact Contract:**
- Artifact type: [code | docs | report | dataset | chart | slide_deck | plan | eval | PR | config | other]
- Required files or deliverables: [exact paths or named artifact]
- Output format/schema: [format]
- Acceptance criteria: [binary checks]
- Verification decision: [canonical typed decision, unchanged]
- Selected verification checks: [check id, method, exact per-CheckSpec command.argv and command.cwd or concrete non-command procedure, expected evidence]
- Expected success signal: [exact pass signal]
- Owner/consumer: [who uses it]
- Non-goals/exclusions: [what not to produce]
**Files:** [list of files to change]
**Architecture Decision Pack:** [ref, or N/A with concrete reason]
- **Pack handoff binding:** [`downstream_bound`; context/journal ref plus atomically bound task-packet and review-scope refs before Build]
- **Independent challenge evidence:** [required when Pack mode=review_intensive; challenge, dissent/validation, resolution, selected-design impact]
**Risks:** [what could go wrong]
**Verification:** [selected checks and binding project checks; test plan only when tests are selected]
**Extension points:** [what varies | variants now or requested | machinery | revisit when, per `references/prompts/solid-principles.md`; or N/A when no code changes]
```

## Executable Task Packet (`execution_intent != prepare_only`)

Medium/Large/Mega authoritative packets preserve identical meaning and role evidence for delegates and direct fallback.

```markdown
### Task [ID]: [short name]
- name: [task packet name; must populate current_task_packet.name]
- packet_id: [stable descriptive canonical identity]
- Observable increment: [what becomes visible/verifiable after this slice]
- Deliverable type: [behavior | artifact | contract | docs | eval | config | migration | refactor]
- Requirement ids: [R# ids from the Requirement Acceptance Map]
- execution_intent: [implement_only | end_to_end]
- feature_preparation_scope: [not_applicable | existing_system]
- approved_feature_preparation_result: [required exact complete typed approved_feature_preparation_result unchanged when execution_intent=implement_only; otherwise N/A]
- Feature preparation evidence ref: [required unchanged evidence artifact ref when feature_preparation_scope=existing_system; otherwise N/A]
- Feature preparation QA/acceptance obligation: [required exact approved object when the preparation result contains future_qa_acceptance_obligation; include requested_scope, execution_prerequisite, and exactly one source binding: source_feature_preparation_evidence_ref for existing_system or source_preparation_basis=not_applicable for not_applicable; otherwise N/A]
- Architecture Decision Pack: [fresh pack ref, or N/A with concrete reason]
- QA evaluation mode: [carry triage value: not_required | optional | required]
- Harness capable: [carry triage value: true | false]
- Build execution lane: [carry triage value: direct_main | bounded_executor | separated_workers]
- Workflow state mode: [carry triage value: inline | journal]
- Pack handoff binding: [discover_only only before Plan; otherwise downstream_bound | context/journal ref | plan/task-packet ref | review-scope ref]
- Plan-mode-none Pack binding: [before Build, atomically set downstream_bound with compact inline task-packet/execution and inline review-scope refs]
- Architecture test obligations: [Pack TDD: carry stable obligation_id/kind/behavior/verification to CodeWriter/BuilderTester; selected Build owner returns exact-once architecture_obligation_coverage]
- Behavior / acceptance criteria:
  - [R#] [binary observable behavior]
  - [R#] [binary observable behavior]
- Files:
  - Create: [exact paths or "none"]
  - Modify: [exact paths or "none"]
- Test: [exact selected test paths or "none"]
- Extension points: [rows from the plan's extension points table that this packet touches, including any refactor-before-extending step, per `references/prompts/solid-principles.md`; or N/A when no code changes]
- Enabling changes included:
  - [setup, contracts, wiring, or "none"]
- Depends on: [canonical packet_ids or empty array]
- Verification / TDD decision:
  - verification_decision_ref: [{artifact_ref, sha256} of full unchanged task-level decision; materialize it for workers]
  - evidence_assessment: [current worker projection only; no stored copy]
  - selected_checks: [ids/method evidence; command CheckSpecs retain literal argv and explicit cwd]
  - selected_check_ids: [due check IDs assigned to this packet]
  - binding_obligation_refs: [exact applicable due tuples `{kind,value,source_ref}`]
  - tdd_applies: [true only when selected_check_ids intersects verification_decision.tdd_choice.applicable_check_ids]
  - RED evidence: [required before production only when tdd_applies=true; test_authoring needs no incoming RED; otherwise N/A, with no fabricated RED]
  - RED test execution: [required only when tdd_applies=true; executable automated-test CheckSpec, literal argv/cwd when command-based or concrete automated procedure, and intended failure; otherwise N/A]
  - Expected failure: [specific intended behavior assertion; never syntax/import/environment failure]
  - Architecture test obligations: [Pack TDD: stable obligation_id/Pack ref/kind/behavior/verification; otherwise N/A]
- Implementation notes / constraints:
  - implementation_notes:
    - [existing pattern to follow, dependency rule, non-goal, or boundary]
- Reuse search:
  - applicability: [applicable | not_applicable]
  - applicability_reason: [concrete reason]
  - searches: [query_or_path | scope | outcome; required when applicable]
  - candidates: [name | location | disposition: reuse | extend | intentional_duplicate | reject_coincidental | reject_independent | rationale]
  - no_candidate_reason: [required when applicable and candidates are empty]
  - decision: [reuse | extend | new | intentional_duplicate]
  - decision_rationale: [why this is the bounded existing-capability decision]
  - divergence_control: [required for intentional_duplicate]
- Verification:
  - verification_decision_ref: [same artifact_ref/SHA-256; never duplicate the decision]
  - evidence_assessment: [current worker projection only; no stored copy]
  - selected_check_refs: [the applicable CheckSpec ids]
  - command argv and cwd: [check_id-bound command CheckSpec; literal argument items, explicit cwd]
  - non-command procedure: [concrete steps/observable result for non-command checks]
  - Expected success signal: [selected discriminating oracle/evidence]
- Evidence to record:
  - [selected-check result, eval fixture, changed file, review note, or artifact proof]
- Loop / Experiment Routing:
  - controller_intensity: [light | standard | strict; standard keeps ordinary medium+ non-harness work out of harness/QA defaults]
  - workflow_experiment_ledger: [N/A unless explicit workflow experiment; otherwise ref]
  - progressive_activation_provenance: [on first activation atomically set positive activation_ordinal; never-activated items omit it; keep ordinals immutable and unique across retained canonical decision-map history, including activation-marked items outside current-map refs, so ascending ordinals reconstruct activated_decision_item_refs before the second activation]
  - progressive_blocked_recovery: [when progressive_discovery_state=blocked retain non-empty blocked_item_refs to canonical status=blocked items with typed recovery; readiness exhaustion uses blocker_kind=readiness_exhausted and keeps the item inactive]
  - loop_readiness_assessment: [N/A unless explicit repeat/optimization loop or second/sequential progressive decision activation; otherwise ref with progressive_sequence_readiness_state=active and progressive_artifact_retention_state=retained, stable identity/shared guard/history and any source-backed bound through pause/blocked/compaction/continuation/third+ activation, retry_or_empty_result_handling, tool_error_handling, low_confidence_escalation]
  - progressive_artifact_retention_state: [not_applicable | retained | terminally_archived; terminally_archived only after progressive_terminal_archival carries explicit final archival/termination evidence, binds current task identity, final decision-map ref, typed archival/termination basis, and resolvable evidence refs proving continuation and reference resolution are impossible as one atomic transition with uncertainty_shape=bounded and progressive_discovery_state=not_applicable; historical consumed and closed markers remain; Task state: completed does not qualify; terminally_archived cannot revert]
  - progressive_terminal_archival: [required when terminally_archived; typed tombstone with current_task_identity, final_progressive_decision_map_ref, final_archival_or_termination_basis, and evidence_refs; missing/dangling/mismatched evidence fails closed]
  - route-clear retired/excluded coverage: [retired_or_excluded_deferred_uncertainty_refs is ordered unique, resolves exactly once, exactly covers current-map deferred uncertainty status retired/excluded, and is traced into the consuming Requirement Acceptance Map as a non-goal or approved exclusion]
  - deferred uncertainty conversion: [each status=unlocked deferred_uncertainty records converted_decision_item_ref to an actionable canonical decision item appearing exactly once in the unlocking predecessor decision_resolution.newly_precise_item_refs]
  - route-clear decision partition: [route_clear_handoff.decisions lists every current-map resolved decision exactly once through canonical decision_resolution.decision_item_ref values; superseded/excluded decisions appear exactly once in exclusions; decisions is non-empty when any current-map decision has status=resolved, and retained historical resolutions for superseded/excluded current-map items are lineage evidence only and do not appear in decisions; decisions is empty only for a legitimate all-excluded route]
  - loop_harness_routing: [ordinary medium+ keeps harness_capable=false; loop artifacts alone do not require harness/QA artifacts]
- Harness routing: [N/A unless harness_capable=true or QA criteria independently apply; otherwise refs to appendix, Done Contract, Harness Recipe, run state, trace/replay, artifact ledger]
- Deviation / rollback rule:
  - [what to do if required files/behavior differ from plan; include rollback/revert boundary]
- Worker result refs: [actual status/evidence returned by the selected owner; display only]
- Coordinator progress: [derive from this packet execution.state/evidence_refs; no second mutable record]
```

## Canonical Packet Plan (`execution_intent != prepare_only`)

Default to one coherent `implementation_steps` increment. Decompose only for acceptance, ownership/context, prerequisites, recovery/rollout or protocol boundaries, never size/file/layer counts. Apply `references/decomposition-plan-review.md`; omit second manifests, one-item rationales, standalone review artifacts and count-selected Architects.

### Stored definition and authority

New producers store `plan_schema_version: "16.0"`, `task_identity`, `plan_version`,
`verification_decision_ref`, `implementation_steps`, `completion_allocation`, and
`approved_plan_identity: {task_identity, plan_version, approval_ref, definition_digest}`
matching independent current approval. Store the unchanged specialist decision
once; packet `verification_decision_ref: {artifact_ref, sha256}` hashes its complete
exclusions, rationale, CheckSpecs and TddChoice.

The approved definition excludes only top-level `approved_plan_identity`,
`reconciliation_provenance` and packet `execution`; all other fields participate.
SHA-256 UTF-8 JSON with sorted keys, no whitespace separators (`(',', ':')`),
`ensure_ascii=False` and no non-finite numbers. Authenticate migration provenance
against independently retained accepted `previous_plan`; preserve presence and
canonical JSON digest on later calls. Fresh plans cannot invent provenance.
Progress preserves approval; material definition changes require deviation/reapproval,
never candidate self-signing.

Each packet stores coordinator-owned `execution`:
`state: PENDING|RUNNING|VERIFIED|BLOCKED|INVALIDATED`, `evidence_refs`,
`input_identity` (object of relevant source/contract/requirement identities), retained
evidence/invalidation `history`, optional historical
`recovery: {attempt_count, no_progress_count}`. Totals neither authorize nor stop
continuation. Repeated work carries independently resolved `context.progress`:
`state`, `resolved_sources`, `action`, optional completed `event`.
Execution carries `progress_guard_ref`,
`action_ref`, `action_admission_ref`. Single-pass work needs no progress object.
Journal tables display canonical state, never another ledger; `DONE` cannot certify `VERIFIED`.

History stays literal. Same-guard `kind: work_checkpoint` requires nonblank
`event_id`/`evidence_ref` and exact full event/assessment or validated compacted
event coverage, regardless of assessment-body availability. Generic pairs/notes/worker-stage
rows assert no checkpoint. Legacy classification requires caller reconstruction
from retained original evidence, preserving facts; unavailable classification remains
an evidence gap.

`completion_allocation` retains task-wide/deferred `requirement_ids`,
`acceptance_criteria`, `selected_check_ids` and exact `binding_obligation_refs`.
The accepted Requirement Acceptance Map governs criteria. Each requirement/check/policy
tuple has a packet/task-wide owner; locally exercised integration may remain due.
Every `tdd_choice.applicable_check_ids` member occurs in
`implementation_steps[].selected_check_ids`, never completion-only instead of
executable TDD. Packets have at most one applicable ID; IDs may repeat across
packets/completion alongside inactive packets. Packet count waives no
integration/independent-review/conditional-QA/harness/final-snapshot gate.

### Packet admission wire boundary

At Plan acceptance/resume/dispatch/verification/completion, invoke installed
`scripts/task-packet-admission.py` with Python 3.9+.
Unix: `python3 scripts/task-packet-admission.py`; PowerShell uses an available Python 3 launcher,
e.g. `py -3 scripts/task-packet-admission.py` or
`& 'C:\Path With Spaces\python.exe' scripts/task-packet-admission.py`, never `.py`
association. Missing/unsupported Python, including manual installs or removal,
means executable admission cannot run: report that packet/delegated admission did
not run, then continue on the ordinary hands-on path with a fresh independent
review, or stop for the user when the task requires strict admission. Never
record or claim admission as passed. Installing Python and rerunning restores
admission. Import-safe
`admission(request)` equals JSON stdin/stdout: exits 0 `accepted`/1 `blocked`;
limits 2 MiB/256 packets; standard library only. No network/commands/arbitrary
reference loading/persistence/retries/dispatch/scheduling. Owners attest
readiness/native isolation/worker behavior; consistency cannot prove unavailable facts.

Request: `boundary: plan|resume|dispatch|verification|completion`, `plan`, `context`,
`target_packet_id` (required only at dispatch/verification), optional `current_task_packet`
for projection comparison. Dispatcher `worker_stage`: inactive `implementation`
(public `production`), `test_authoring`, `final_verification`; active
`test_authoring`, `pre_production_red`, `production`, `green`, `refactor`,
`refactor_verification`. Handoffs project only writer
`worker_stage: test_authoring|production|refactor` or builder
`verification_stage: pre_production_red|final_verification` into `current_task_packet`
and its top-level alias; actual cycle evidence distinguishes GREEN/REFACTOR.
`inline_worker_stage`, when present, must match. Stored worker_stage is forbidden;
definition digests stay unchanged. Initial bounded production accepts planned RED;
the SAME executor observes current meaningful RED before production edits.
Test authoring changes tests only, without incoming RED. Inactive refactor uses
production then verification, never refactor dispatch; active production/refactor
retain exact RED/GREEN gates.
The prior source Writer must be terminal before same-packet redispatch, including
verification. RUNNING stages reuse their admission; completed cycles precede
subsequent blockers. The
[common task-level stagnation guard](operating-guidance.md)
controls stagnation. The common policy is `references/operating-guidance.md` in this
skill folder, a synced copy of the framework's canonical guidance. It owns transition/migration
wire and action-bound unblocks. Optional frozen `action.member_scope` binds exact
canonical members through independent approved grouping authority. Isolated siblings
join one admission once; ordinary dispatch gates remain. One complete terminal
member-cycle barrier closes the lead checkpoint; partial results wait without
checkpoints. Closed group/member replay is invalid through compaction.

Before spawn retain accepted `canonical_plan`, `canonical_context` and optional
`canonical_progress_state` together. Validate original v14/v15 authority before fixed
v14 → v15 → v16 normalization; preserve both digests and mapping provenance without
business reapproval for proven-equivalent representation. Historical totals alone
prove neither a fresh window nor a stall. Existing owners persist evidence without
redefining work. The Orchestrator independently resolves `context`; candidates cannot
supply approval/proof. It contains:

- `task_identity`, `approved_plan_identity`, the full unchanged
  `verification_decision`, `verification_decision_ref`, and current canonical
  `evidence_assessment` from their existing owners;
- `requirements: [{requirement_id, acceptance_criterion}]` for every accepted
  map entry; `required_completion_allocation` with the same four allocation keys
  fixing independently due integration/deferred obligations;
- `readiness: {execution_intent, ready, route_clear, plan_review_required,
  plan_review_ref?, plan_review_applicability_ref?}` projected only after existing
  Discover and retained progressive route-clear/consumption/readiness gates pass;
  preparation-only and unresolved progressive discovery admit no execution. The
  review ref resolves `review_authorities` (subject plan); a not-required decision
  resolves `plan_review_applicability_authority`;
- `plan_approval_authorities` keyed by approval ref; `execution_actor_bindings`
  per packet with `execution_stage` for direct_main; `writer_actor_ids` and
  `builder_actor_ids` when separated workers supply Builder evidence;
- `current_input_identities: {packet_id: {reuse_digest, ...}}` (caller-resolved;
  default digest-mode GREEN reuse compares `reuse_digest`, defined solely by
  assistant-tdd `contracts/output.yaml` `green.reuse_digest`; only opt-in
  `reuse_identity_mode=detailed` adds `relevant_input_identity` and
  `verification_reuse_authority`) and
  `packet_evidence: {packet_id: resolved_current_evidence}` and optional independently retained historical
  `recovery_counters: {packet_id: {attempt_count, no_progress_count}}`;
- `test_applicability: {packet_id: resolved_projection}` from the existing
  verification/binding applicability owner. Each row binds exact current
  `approved_plan_identity`, `packet_definition_digest`, `input_identity`,
  `build_execution_lane`, `verification_decision_ref`, ordered unique
  `selected_check_ids` and exact due `binding_obligation_refs`; it carries
  `status: required|not_applicable`, nonblank `resolution_ref` and `rationale`.
  Resolve actual CheckSpec claims/oracles/procedures and binding obligations;
  never infer no-tests from method, technique, command presence, file type or
  inactive TDD. Missing/unresolved/stale/conflicting rows block dispatch and
  verification, though pending Plan construction may remain unresolved.
  This context-only projection adds no stored definition field or second ledger;
- `build_execution_lane`; `workspace: {mode: shared|unknown|isolated,
  active_source_writer_ids: [...]}` independently resolving active/unfinished dirty
  writers (candidate state cannot remove them), with
  `isolation: {packet_id: {current, input_identity, runtime_evidence_ref,
  workspace_identity}}` only when independently current runtime evidence actually
  supports isolation. Different files or branch names alone are insufficient;
- `previous_plan`: independently retained last accepted snapshot of this definition, required on resume and every canonical Plan/dispatch/verification/completion with current or prior migration provenance. Preserve provenance presence, canonical JSON digest and scalar types; only verified legacy normalization creates it. Retain VERIFIED until helper invalidation of changed witnesses; block caller downgrades. Preserve spent counters, evidence refs and history;
- at completion, `current_snapshot_identity`, `required_terminal_gates` (includes
  `independent_review`, plus QA/harness only when already triggered), and
  `completion_evidence` from the existing completion/review/QA owners. Resolve
  each review/required-QA canonical_review_ref through review_authorities with
  actual role, canonical source, approval/snapshot and native dispatch bindings.
  QA retains its actual verdict and exact independently accepted
  qa_acceptance_context (source_ref, acceptance_criteria); it cannot substitute
  final-review ref/actor/invocation. Historical completed sources bind original
  approval/provenance, snapshot, actor and policy; migration alone grants no
  completion exemption. These are caller-owned projections of existing sources,
  not another ledger or a relabelled QAEvaluator return;
- `historical_plan_attestation: {schema_version, verified, producer_ref,
  definition_sha256}` when a v14/v15 plan claims its original approval without
  current plan review; a version label alone grandfathers nothing.

Plan review is re-checked at dispatch, verification and completion. Plan, final
and QA review authorities are distinct actors; a plan review's `approved_plan_ref`
is the reviewed definition, never the later approval_ref. `separated_workers` with
Builder evidence requires `builder_actor_ids`. Lane/actor stamps are immutable once
the packet is RUNNING, BLOCKED or VERIFIED (or INVALIDATED from those) under the
current stamp, or has old-actor evidence beyond the latest `stamp_baseline` history
row; before then only a newly admitted dispatch may replace them, keeping the
replaced stamp in `execution.history`.
Caller-trust boundary: caller-resolved values such as historical attestation,
current digests and actor ids are trusted inputs. Admission checks their shape and
consistency; reviewer independence comes from fresh reviewers, not from the script.

Results contain `status`, stable `code`, `path`, `details`. Accepted projections
contain `canonical_plan` and deep `current_task_packet`: canonical packet, unchanged
`verification_decision`, current `evidence_assessment`, exact `approved_plan_identity`.
Blocked plans retain reconciled INVALIDATED state/history without dispatch authority.
Graded blocked output allows only optional string `summary` and
`packet_admission: {status, code, canonical_plan?}`; any plan exactly matches the
helper's blocked plan, including JSON types. Reject unknown fields/containers and
external readiness/verified/current-task-packet claims. Persist through existing
tooling. Preserve authorized absolute/relative/Windows path/verification-target
strings; admission resolves neither paths nor access. Approval/permissions control
execution. Unapproved scope, NUL strings, unknown versions/operations, unsafe IDs,
malformed/mixed forms, ambiguous identity/allocation and graph cycles fail closed.

Dispatch requires the target PENDING, current inputs, every prerequisite
current/evidence-bound VERIFIED, and the same task-level shared progress guard permitting the action. Shared or
unknown source writers serialize. Overlap additionally needs independent current
runtime facts proving distinct isolated workspaces. Relevant input changes
invalidate the affected packet and transitive dependents that consume its result;
keep previous evidence and counters. Unrelated branch/HEAD changes are inspected
and reuse evidence only when relevant identities still match.

For packet verification, `packet_evidence[packet_id]` binds the exact
`approved_plan_identity`, `packet_definition_digest` (canonical packet without
`execution`, same JSON encoding), `input_identity`, `build_execution_lane`,
`implementation_evidence_ref`, `native_evidence_ref`, conditional independent
`builder_evidence_ref`, and `self_check: {result: passed, evidence_ref}`. Its
`acceptance_results` lists every exact criterion once with `result: passed` and
`evidence_ref`. `validation_results` retain the actual selected-check rows:
`selected_check_ids`, exact due `binding_obligation_refs`, `result: passed`,
`evidence_ref`, and either `executed_command: {check_id, argv, cwd}` for a sole
command CheckSpec or its unchanged concrete `procedure`. A binding with no check
row uses `binding_results: [{binding_obligation_ref, result: passed, evidence_ref}]`.
Missing, failed, partial, stale, wrong-command/cwd/procedure/binding/lane/self-check
or omitted criteria evidence prevents VERIFIED; worker DONE cannot substitute.

Active TDD additionally requires the exact `red_check_id`, `red_command`,
`red_cwd` and `expected_red_failure` on the approved packet. Omit the actual cycle
ref until RED starts; then retain it under `execution.tdd_cycle_log_ref` and expose
its exact top-level alias only in the materialized worker projection.
Exactly one due selected ID intersects the unchanged applicable IDs; split packets
for multiple applicable IDs. The trusted caller resolves `tdd_cycle` from the same
current canonical assistant-tdd `cycle_log` reference: its `red` is the unchanged
Builder/Tester RED evidence with seven required fields (`check_id`, `test_file`,
`test_name`, `command`, `cwd`, `failure_summary`, `right_reason`), preserving any
producer metadata; its `red_phase` is the unchanged actual
`cycle_log` entry's `red` object, including all retained invocations. Neither is
an approved definition field: store them only in resolved caller evidence, never
on the canonical Plan or packet. The helper neither loads refs nor establishes
producer provenance; candidate assertions cannot supply their own proof. The trusted
producer/resolver validates the COMPLETE canonical `red_phase`, including every
supplied `check_id` resolving to a selected CheckSpec with exact selected `argv`/`cwd`.
The helper checks retained invocation shape and exactly one matching authorizer's
consistency; it does not revalidate other supplied IDs against selected CheckSpecs.

`red_phase` requires `verified_failing: true`, nonblank `failure_reason`, and
`test_file`/`test_name` equal to the handoff evidence. Every `command_results`
entry retains a nonblank `target`, a nonempty literal string `argv` (nonblank
executable), explicit nonblank `cwd`, `result: passed|failed|partial|unavailable`,
and `freshness: current|stale|unknown`; optional `check_id`, `test_file`, and
`test_name` values are nonblank strings when present. Exactly one invocation
matches all of the sole selected/applicable `check_id`, planned `argv`/`cwd`,
handed-off `test_file`/`test_name`, `result: failed`, and `freshness: current`.
Other invocations validated by the trusted producer/resolver against the complete
canonical contract, including unrelated current failures, remain unchanged and do
not authorize edits; duplicate matching authorizers block.

`expected_red_failure` exactly equals the unchanged CheckSpec oracle. Actual
`failure_summary`, `right_reason`, and producer `failure_reason` retain observed
diagnostics, not oracle copies. The TDD producer/trusted resolver adjudicates
right-reason failure in `verified_failing`; the helper checks typed/current
invocation consistency without prose comparison or invented evidence. Production
requires valid actual RED.

Only admitted separated Code Writer production/refactor receives unchanged deep
`red_evidence`, including all seven fields and producer metadata. Other
stages/lanes and stored definitions omit it; `red_phase` is not projected.
Existing `green` with `all_tests_pass`, `production_file`, `command`, `cwd`, and
`invocation_ref`, and `refactor` with `all_tests_pass`, `changes_made`, `command`,
`cwd`, and `invocation_ref` (distinct when REFACTOR executed; equal to
`green.invocation_ref` for no-change `verification_disposition=reuse_green` with
zero new invocations and `green.reuse_digest`) remain consistency projections of actual owner evidence, never a substitute log or permission to fabricate phases. Preserve
lane-specific RED/production/GREEN/refactor ownership. Inactive TDD creates no RED
obligation. Existing identity, lane, input freshness, stage, and projection-equality
guards remain required alongside this current producer proof.

Completion evidence binds exact approved identity and `snapshot_identity`, carrying
result/criterion/binding rows for `completion_allocation`. Each already-required
terminal gate has `{passed, snapshot_identity, after_integration, evidence_ref}`
under `terminal_gates`, resolved from canonical current review/QA/harness results.
The Orchestrator validates integrated checks before fresh independent review and
projects real post-integration evidence. Helper consistency neither replaces
canonical review contracts nor waives due gates.

### Verified v12/v13 slice compatibility

Read-old/write-new requires independently verified v12/released-v13 producer/version,
original `slice_manifest` and `implementation_steps`. Untagged source stays unchanged;
optional `schema_version` equals trusted producer.schema_version. Contradictions,
unknown versions, unreleased canonical13 and mixed markers block. `context.legacy`:
`producer: {schema_version: "12.0"|"13.0", producer_ref, verified: true}`,
unchanged `source_sha256`, `source_identity` equal to independently approved
`approved_source_identity`, `completion_allocation`, retained `source_evidence_refs`.
Released-v13 requires `producer.runtime: claude|codex|gemini`; missing/unknown blocks.
Claude/Codex require original writer_selection; Gemini retains native fallback.
Original worker_stage must be a writer enum and active separated v13 requires it.
Preserve source selection/stage/runtime/version, bytes, hashes and results in
immutable provenance, never as current authority or another ledger.

Single-packet slices map safe descriptive `slice_id` to `packet_id`. Multiple packets
need unique safe stable `task_id` values or exact-once source-bound
`packet_mapping: [{source_packet_index, slice_id, packet_id}]` covering every original.
Never guess producer/version, sanitize IDs, merge or drop work. Conserve acceptance,
requirements, CheckSpecs and bindings through original packet and explicit task-wide
allocations. Expand each prerequisite to ALL mapped packets; chain same-slice packets
conservatively. Validate dependencies/conservation; ambiguity, stale/conflicting
identities, missing allocation, unsafe mapping, mixed forms or cycles block.
Historical status never verifies new work: retain refs/results under reconciliation
provenance and rebind current owner evidence before VERIFIED. Store mapping only in
that provenance; new producers emit canonical v16. Every normalized boundary requires
independently retained accepted `previous_plan` when either snapshot has provenance.
Preserve presence and canonical JSON digest: no deletion, invention in fresh v14,
or Python scalar equality as authentication.


Caller-owned stage proof uses existing context/evidence:
`context.writer_actor_ids: {packet_id: native_actor_id}` records independently
observed current identities when available. `packet_evidence[packet_id]` retains
approved_plan_identity, packet_definition_digest, input_identity, lane,
`writer_actor_id`, and conditional `tests: {mode: authored|reuse, evidence_ref, writer_actor_id?}`.
Resolved `required` preserves assertion-source proof: authored tests require exact
trusted actor equality; reuse retains existing assertions without invented authoring.
Resolved `not_applicable` omits `tests` and requires inactive local TDD; it cannot
authorize test authoring/RED or waive native writer, identity, lane, self-check,
acceptance, selected/binding, Build or terminal guards. Initial new-agent
test_authoring or genuine initial production with no-tests, reuse or bounded
execution may lack a prior actor before creation. Record the actual returned actor;
subsequent production after authored tests and refactor require exact nonmissing
equality, not a configured agent name. Wrong/missing/stale proof blocks. These
existing dispatch/cycle records neither attest dispatch through consistency alone,
invent authorship, nor create another ledger. Earlier verifier-authored RED stays
historical and cannot become current writer-owned authorizing evidence.

### Candidate adoption

Schema/prose consistency and local controls prove no native consumption,
isolation telemetry or total-cost benefit. Default installation/promotion requires
current regression/obligation evidence and a separately approved native comparative
pilot. Before calls, fix exact supported runtime/model, call/elapsed/token limits,
stop conditions and benefit threshold. Four paired scenarios permit eight top-level
task runs; internal turns/child calls consume separately approved resources.
Missing capability/resource approval remains explicit. Ordinary tasks inherit
no experiment; static byte/word counts establish no efficiency.

### Current-cycle stage ordering

Resolve current-cycle progress under unchanged approval, packet/input and cycle
reference. Existing cycles cannot replay test_authoring/RED; passed GREEN or
started REFACTOR blocks production; fully passed REFACTOR blocks all redispatch.
Failed/incomplete GREEN permits production under the same approved guard/current
cycle. No stage ledger. Bounded pre_production_red/green materialize public
production; refactor_verification materializes refactor. That executor owns actual
invocations; aliases grant no premature edit. Stored work stays stage-neutral.

## Medium Tasks — Standard Plan (`execution_intent != prepare_only`)

Fill during Plan; Security/Operability stays optional. Plan approval alone does not settle an unanswered product choice; an explicit answer that accepts a clearly presented choice resolves it without ritual reconfirmation.

```markdown
## Checks and status
[Per `workflow-controller.md` "Plan file"; outside the approved definition, so updating it changes no approval]
- Updated: [date and commit]
- Approval: [not needed | waiting for the person | given (date), rests on (message) | unattended | only for the person's own plan: waiting for the plan review, rests on (message)]; plan review: [result]
- Branch and work folder: [branch], [folder; leave it out of a copy that leaves this machine]
- Next step: [exact next action]
- Open questions: [number, where it was asked, and the steps that wait for it; or none]
- Steps: [ ] [step] ...

| Check | How it is run | Must show | Before the first edit | Latest, with commit |
|---|---|---|---|---|

## Decision summary
[Slots per SKILL.md "Decision summary"; omit empty ones]
- Ask (while a decision is pending): [decision; recommendation or none; whether it can be undone]
- Decisions: [one row per decision: owed with options and recommendation, or made with its date]
- Needs you: [actions only the user can take]
- How sure: [what is not verified; what would change the recommendation]

## Goal
- [Discovery outcome]

## Requirement Acceptance Map
- Intended outcome: [one outcome]
- Assumptions/defaults: [sourced technical defaults/authoritative behavior; rationale]
- Open material questions: [none before approval]
- Non-goals: [exclusions]
- Entries: [requirement_id -> acceptance criterion -> verification method -> evidence pending -> manual scenario or N/A]

## Triage result
- Task type: [feature | bugfix | refactor | migration | rewrite | config | infra | security | docs | spike]
- Risk tier: [low | moderate | high | critical]
- Controller intensity: [light | standard | strict]
- Plan mode: [approval_required]
- QA evaluation mode: [not_required | optional | required]
- Harness capable: [true | false]
- Build execution lane: [direct_main | bounded_executor | separated_workers]
- Workflow state mode: [inline | journal]
- Architecture design mode: [not_applicable | lightweight | required | review_intensive]
- Architecture trigger reasons: [concrete evidence, or N/A reason]
- Required gates: [common gates + task-category gate packs from references/triage-rubric.md]
- Required agents: [roles/skills per triage]
- Subagent policy state: [not_required | delegation_triggered | delegation_opted_out | subagents_unavailable | policy_disallowed]
- Subagent execution mode: [delegated | direct_fallback | not_applicable]
- Subagent trigger scope: [user/AGENTS.md/skill source; covered roles/phases/actions, or none]
- Policy blocking source: [policy_disallowed only: exact active rule; confirm no applicable user/AGENTS/skill exception permits delegation]
- Search mode: [none | lightweight | candidate_search]

## Constraints & decisions (from Discovery)
- [question]: [answer and rationale]
- Assumed (not explicitly asked): [only source-backed technical defaults or applicable authoritative behavior, with source and rationale; no unanswered new material product choices]
- Non-goals: [exclusions]
- Reuse search: [copy CodeMapper result: concrete not_applicable reason; otherwise searches, candidates/no_candidate_reason, decision, decision_rationale]
- Implement-only preparation result: [execution_intent=implement_only: copy the exact typed approved_feature_preparation_result, feature_preparation_scope, and applicable evidence/basis unchanged into every implementation step and task packet; otherwise N/A]

## Architecture Decision Pack
- Pack ref / mode: [ref] | [lightweight | required | review_intensive], or `N/A: [concrete reason]`
- Handoff binding: [discover_only: context/journal ref only; downstream_bound: context/journal, plan/task-packet, and review-scope refs atomically bound before Build]
- Freshness: [revision/greenfield; sources; invalidators]
- Facts versus assumptions: [compact refs]
- Independent challenge evidence: [required for review_intensive: challenge, dissent/validation, resolution, selected-design impact]
- Design-pressure checks: [control/early exit, ownership/disposal, resource envelope, extension registration, representative path]
- Material design questions: [resolved before approval; question refs]
- Boundaries / ownership / lifecycle: [table/ref]
- Type Ledger: [semantic types; primitive exceptions/conversions; extension seams]
- Interface evolution: [owner/consumer; input/output/failure; compatibility/versioning/adapters]
- Quality scenarios: [attribute/workload; budget/unknown; measurement/failure]
- Selected design / genuine alternatives: [decision/tradeoffs]
- Verification / review scope: [command/method; success/failure; reviewer checks]

## Research (current state)
- Modules/subprojects: ...
- Key files/paths: ...
- Entrypoints: ...
- Configs/flags: ...
- Data models: ...
- Existing patterns: ...

## Architecture
- Current architecture: [existing/new]
- Architecture for this change: [pattern]
- Layer rules: [boundaries]
- Dependency direction: [A → B → C]
- New files placement: [file → location/rationale]
- Extension points: [what varies | variants now or requested | machinery | revisit when, per `references/prompts/solid-principles.md`; or N/A when no code changes]

## Analysis
### Candidate search summary
- Candidate search summary: [candidate_search: selection/rationale; otherwise N/A]
- Candidate archive: [{agent_state_dir}/candidate-search.md if allowed; otherwise inline]
- Goal tree source: [acceptance/slice criteria]

### Options
1. [approach] — [tradeoff]
2. [approach] — [tradeoff]

### Decision
- Chosen: [#] because [reason]

### Risks / edge cases
- [risk]: [mitigation]

## Decomposition self-check

Author preparation only; the fresh independent plan review (`review_subject=plan`) is recorded separately as the compact `plan_review_result`, or as the structured plan batch when persisted/executable admission applies.

- Scope understanding: [pass/fix; evidence]
- Packet count: [minimal count; extra-packet purposes]
- Dependency order: [summary]
- Output-plan match: [artifact/verification alignment]
- Broad-split rejection: [prove layer-only, module-only, folder-only, feature-only, setup-only, contract-only, and broad component-style splits rejected unless verified deliverable artifact slices]
- Decision: proceed | revise_decomposition | return_to_discover

## Artifact Contract

- Artifact type: code | docs | report | dataset | chart | slide_deck | plan | eval | PR | config | other
- Required files or deliverables: [exact paths/artifacts]
- Output format/schema: [markdown/json/yaml/csv/pdf/etc.]
- Acceptance criteria: [binary user-visible acceptance]
- Verification command or method: [command/inspection/manual validation/review gate]
- Expected success signal: [passing output/artifact/PR/CI/review]
- Owner/consumer: [recipient/runtime]
- Non-goals/exclusions: [exclusions]

## Loop / Experiment Routing

For explicit workflow experiments, explicit repeat/optimization loops, or
second/sequential progressive decision activation only. Ordinary medium+ keeps
`harness_capable=false`; loop artifacts alone do not require Done Contract, Harness
Recipe, Trace Ledger, Replay Packet, Artifact Reference Ledger, or QA evaluation.

- workflow_experiment_ledger: [N/A unless explicit workflow experiment; otherwise compact ref with hypothesis/intervention/signal/measurement/baseline/status/evidence/decision/next check]
- progressive_activation_provenance: [on first activation atomically set positive activation_ordinal; never-activated items omit it; keep ordinals immutable and unique across retained canonical decision-map history, including activation-marked items outside current-map refs and across resolved/blocked/superseded/excluded status and compaction, so ascending ordinals reconstruct activated_decision_item_refs before the second activation]
- progressive_blocked_recovery: [when progressive_discovery_state=blocked retain non-empty blocked_item_refs to canonical status=blocked items with blocker_kind/blocker_reason/unblock_condition; readiness exhaustion uses blocker_kind=readiness_exhausted and keeps the proposed item inactive]
- loop_readiness_assessment: [N/A unless explicit repeat/optimization loop or second/sequential progressive decision activation; otherwise compact ref with progressive_sequence_readiness_state=active and progressive_artifact_retention_state=retained, stable readiness identity/map/shared guard/cumulative history; while active retain the same record through durable route-clear consumption, then set closed. After progressive_sequence_readiness_state becomes closed, retain the same record while the task remains active/resumable or compacts; only explicit final archival/termination transition to terminally_archived permits omission. Task state: completed does not qualify, and terminally_archived cannot revert. Never reopen or reset; retain loop type/trigger/verifier/stop/budget/tool access/state tracking/retry_or_empty_result_handling/tool_error_handling/low_confidence_escalation/rollback/harness routing; max_iterations is optional, only for an explicit user or evidenced resource bound with iteration_bound_source_ref; preserve that bound when supplied]
- progressive_artifact_retention_state: [not_applicable | retained | terminally_archived; terminally_archived only after progressive_terminal_archival carries explicit final archival/termination evidence, binds current task identity, final decision-map ref, typed archival/termination basis, and resolvable evidence refs proving continuation and reference resolution are impossible as one atomic transition with uncertainty_shape=bounded and progressive_discovery_state=not_applicable; historical consumed and closed markers remain; Task state: completed does not qualify; terminally_archived cannot revert]
- deferred uncertainty conversion: [each status=unlocked deferred_uncertainty records converted_decision_item_ref to an actionable canonical decision item appearing exactly once in the unlocking predecessor decision_resolution.newly_precise_item_refs]
- route-clear decision partition: [route_clear_handoff.decisions lists every current-map resolved decision exactly once through canonical decision_resolution.decision_item_ref values; superseded/excluded decisions appear exactly once in exclusions; decisions is non-empty when any current-map decision has status=resolved, and retained historical resolutions for superseded/excluded current-map items are lineage evidence only and do not appear in decisions; decisions is empty only for a legitimate all-excluded route]
- loop_harness_routing: [ordinary medium+ keeps harness_capable=false; loop artifacts alone do not require harness/QA artifacts]
- Progressive current map: [N/A for ordinary bounded work with progressive_route_clear_consumption_state=not_applicable and progressive_sequence_readiness_state=not_applicable, or after progressive_artifact_retention_state=terminally_archived; otherwise retain the retained canonical reference chain. The current map decision_item_refs and deferred_uncertainty_refs are non-empty, ordered unique, and each resolves exactly once to canonical typed entries; every current-map deferred uncertainty retains unlocking_decision_item_ref to a current-map predecessor; retired/excluded/history entries may remain outside current refs]

## Harness Appendix Routing

Medium+ harness-capable work loads `references/plan-harness-appendix.md`; otherwise `N/A: [reason]`.

- appendix_status: [required | N/A: reason]
- controller_intensity: [light | standard | strict + reason]
- done_contract_ref: [section/ref, or N/A: reason]
- harness_recipe_ref: [section/ref, or N/A: reason]
- harness_run_state_ref: [section/ref, or N/A: reason]
- trace_ledger_ref: [section/ref, or N/A: reason]
- replay_packet_ref: [section/ref, or N/A: reason]
- artifact_reference_ledger_ref: [section/ref, or N/A: reason]
- qa_evaluation_mode: [required | optional | not_required + reason]
- qa_trigger_reason: [QA required positive triggers: explicit QA/acceptance evaluation request, accepted Done Contract, harness-capable acceptance scope, domain-scored scope, or scoped UI/visual/product/UX/docs/DX acceptance. QA non-triggers: template labels/placeholders, generic acceptance criteria labels, optional/not_required reasons, delegation/source-changing work alone, and ordinary medium+ code-review-only/source-changing work.]

## Canonical implementation_steps

Store `implementation_steps` once; progress/worker views reference approved definition/completion allocation.

## Task packets
Use Executable Task Packet structure/order and approved-definition deep worker projections.

## Work split
[Only for two or more pieces, per `sub-task-brief-template.md` "Work split"; a view of `implementation_steps`, not a second list]

| Piece | Who | Files it owns | Done when | Waits for | Delivered as |
|---|---|---|---|---|---|

## Existing-system feature preparation (when `feature_preparation_scope=existing_system`)
- Feature-preparation evidence ref: [stable `feature_preparation_evidence.ref`]
- Behavior/work classification: [each scoped item id + behavior_status + work_status]
- Execution status: [`Execution not started` for prepare-only | evidence completed before Build for end-to-end | approved evidence ref resolved for implement-only]
- Plan/readiness result: [implementation steps or the exact evidence gap/conflict]
- Product questions: [only rows admitted by the canonical evidence matrix]
- Future QA/acceptance obligation: [`feature_preparation_result.future_qa_acceptance_obligation` or N/A]
- Approved QA/acceptance obligation: [`approved_feature_preparation_qa_acceptance_obligation` for implement_only; preserve requested_scope and execution_prerequisite plus exactly one source binding; set `qa_evaluation_mode=required` and route post-Build Code Reviewer then QA Evaluator, or N/A]
- Future harness obligation: [`feature_preparation_result.future_harness_obligation` or N/A; preparation keeps `harness_capable=false`]

For `prepare_only`, return `feature_preparation_result`: scope, applicable evidence
ref, gaps, open decisions, implementation implications, recommended next step,
`execution_status=not_started`; no execution handoff. Optional medium+ readiness
planning needs no implementation approval; name approval/delegation as the next
implementation state, never a preparation gate.

## Tests to run
- [command]: [what it validates]
```

## Large / Mega Tasks — Full Plan (`execution_intent != prepare_only`)

Extend Medium with Security/Operability for auth, external inputs, infrastructure or multi-module boundaries.

```markdown


## Security considerations
- Data classification: [PII/auth/payments/external inputs?]
- Auth changes: [authentication/authorization changes?]
- Input validation: [inputs/validation]
- Secrets handling: [secret storage/injection]
- Threat model needed: [yes/no — yes if auth, PII, payments, or external inputs]
- Dependencies: [new packages/vulnerabilities?]

## Operability
- SLO impact: [service reliability effects]
- Monitoring: [new metrics/dashboards/alerts]
- Instrumentation: [new-path logging/tracing/telemetry]
- Rollback strategy: [safe undo]
  - Feature flag: [yes/no]
  - DB migration reversible: [yes/no/N/A]
  - Revert commit sufficient: [yes/no]
- Runbook updates: [runbook changes]

## Large/Mega addenda
- Triage result: inherit Medium `Subagent policy state`, `Subagent execution mode`, `Subagent trigger scope`, `Search mode`.
- Architecture: include LSP and ISP in addition to SRP/OCP/DIP.
- Decomposition self-check: inherit Medium, including `- Broad-split rejection:` proof.
- Harness Appendix Routing: inherit Medium refs; load `references/plan-harness-appendix.md` only when harness-capable.

## Tests to run
- [command]: [what it validates]
```

## Which tier to use

| Task Size | Template | When Security/Operability sections are needed anyway |
|-----------|----------|------------------------------------------------------|
| Small | Inline | Never — if it needs these, re-triage as Medium |
| Medium | Standard | Promote to Full if the task touches auth, PII, payments, or infra |
| Large | Full | Always |
| Mega | Full (per slice) | Always |


## Context Budget

- Exact/pinned: [goal, criteria, constraints, errors, scoped files, validation]
- Summarized: [logs, tool output, history, repetitive evidence]
- Omitted/deferred: [out-of-scope files/results and why]
- Split/delegation plan: [slice/task split when material exceeds one faithful context]

## Pattern Retrieval

- Similar patterns searched: [real repo paths or search queries; no placeholders]
- Canonical pattern used: [real repo path, or N/A with no-pattern rationale]
- Counterexample/edge case checked: [real repo path, or N/A with explanation]
- No-pattern rationale: [when no local pattern exists]
