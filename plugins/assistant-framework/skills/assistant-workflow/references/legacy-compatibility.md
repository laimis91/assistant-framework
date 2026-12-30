# Workflow packet compatibility

Load only when resuming older serialized workflow packets. Current schemas remain
in `contracts/`; this reference does not reinterpret historical evidence.

- v12 → v13: refresh active separated TDD through `build-worker-protocol.md`
  and current handoff stage/selection contracts. Earlier verifier-authored RED
  remains historical; never relabel it or infer current authorization.
- v14 requires assistant-verification and preserves assistant-review. Use the
  `packet_admission` selector and the
  [v12/v13 slice rules](#verified-v12v13-slice-compatibility); released13 and unreleased
  canonical13 are not interchangeable. Before Build, older packets need a current
  verification decision and matching TDD projection, never inferred checks or RED.
- Pack `selected_alternative_id` remains stable; verified `quality_scenario_id`
  resolves verification identity. `review_result` retains canonical references.
  Plan binds task/review refs as `downstream_bound` before Build (inline at pre-Build
  for `plan_mode=none`). Material invalidation clears them through refresh, re-plan,
  and reapproval.

Use current input/output/phase-gate/handoff and admission rules for the selected
boundary. A successful historical run is not evidence of current closure.

- v14 → v15: validate the original definition/approval first. `normalize_v14` retains source and normalized digests and fixed packet mapping; persist returned canonical_plan/canonical_context together. Preserve scope, exact checks/TDD, actors, inputs, running admission and results. Historical counts do not establish progress or grant a new window; reconstruct only retained observations or report the gap. No new business approval solely for equivalent representation.
- v15 → v16: validate the original v15 definition/approval first; `normalize_v15` performs the same identity-only migration with source/normalized digests and provenance. Historical v15 direct-fallback review/QA labels stay readable; current completion still needs newly created independent reviewer/QA evidence. A v15 `inline_direct` lane label stays readable; it maps to `direct_main` only with retained main-actor runtime evidence, otherwise record a reconciliation gap. Historical v15 compact `fresh_review_result.findings` string lists stay readable as-is; they are never certified current, and Workflow 16.0 producers record `{aggregate_finding_id, file_line, description}` rows.
- v16 → v17 (contract set only): Workflow 17.0 replaced the Node change-impact checker and its receipt with assistant-review's expanded-work checklist. `change_impact_evidence`/`change_impact_context` carry `checklist_result_ref` instead of `validator_result_ref`. The plan representation did not change, so `plan_schema_version` stays `16.0`, admission needs no migration, and an approved running plan keeps its identity and approval. A retained envelope that carries `validator_result_ref` stays readable as a past checker run but is not a current checklist result: record the checklist before the next mutation dispatch or completion. Review authority facts from producer 10.0 and 11.0 are both current.
- v17 → v18 (contract set only): Workflow 18.0 loosened when `workflow_state_mode` must be `journal`. A wait, delegated work, a continuation or explicit persisted state needs a journal only when no plan file carries it; `inline` now means carried in the plan file, or in the reply for small work. The enum values, the plan representation and `plan_schema_version` `16.0` did not change, so admission needs no migration and an approved running plan keeps its identity and approval. A retained v17 journal stays readable and current after reconciliation: continue it, or move its approval, plan review result, branch, checks, finished steps, open questions and next step into the plan file and link the two.
- v18 → v19 (contract set only): Workflow 19.0 removed fields that no role prompt, gate or check used. The CodeWriter return no longer requires `tests_written` or `deviation_detected` (`deviation_details` reports a deviation, under `status: DEVIATED` or any other status), and its `current_step` is required only when no `current_task_packet` is passed. The BuilderTester `build_command`, the `candidate_search_goal` input and the `user_approval` value `not_required_small` are gone, as is Triage gate T2, which checked a size-to-phases table that no longer exists. The Discover route-clear gate merged into `INV_PROGRESSIVE_ROUTE_CLEAR`, and the Design gate now names the selected Design phase instead of a phases list; when it applies did not change. The plan representation and `plan_schema_version` `16.0` did not change, so admission needs no migration and an approved running plan keeps its identity and approval. A retained v18 record that carries a removed field or value stays readable: treat a retained `deviation_detected: true` as a reported deviation, ignore the other removed fields, and read `not_required_small` as no user confirmation needed.
- v19 → v20 (contract set only): Workflow 20.0 no longer asks for the full number of reviewers in every round after fixes. A round can be a changes-only one with one new reviewer when assistant-review 12.0 allows it, and the final `spec_review_result` and `fresh_review_result` can come from such a round. The plan representation and `plan_schema_version` `16.0` did not change, so admission needs no migration and an approved running plan keeps its identity and approval. Review authority facts from producer 10.0, 11.0 and 12.0 are all current. A saved review or QA wrapper of an earlier Review version still counts as stale on resume ([task state](task-state-reconciliation.md)): run that review again.

## Verified v12/v13 slice compatibility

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
that provenance; new producers emit canonical v16.
- Release 0.2.53 (contract set stays 19.0): a review of a change to a skill or other agent instructions needs `semantic_contract_checks`, returned for a brief written after assistant-review was loaded. A review known to be finished before that release, for example from its date or the version in the plan file, stays valid without them. When its age is unknown, treat it as a current record: it needs a new review with the checks.
- Release 0.2.55 (contract set stays 19.0): `fresh_review_result` and `plan_review_result` always carry `remarks`, an empty list when no round left one. Reviews finished before that release stay valid without them. When a review still under way has earlier rounds with no record of remarks (an empty list is a record), or only a count above zero, report those as unknown, not as none.
- Release 0.2.56 (contract set stays 19.0): the lead can raise a remark to a finding, and `remarks` holds only those it left unfixed. Reviews finished before that release stay valid as rated.
