# Review Loop

Load this reference before the first REVIEW step.

Each Reviewer that REVIEW dispatches runs as the `code-reviewer` role, or as the
`reviewer` compatibility role for an existing handoff that names it. Where the
runtime has no installed agent of that name, which is normal for a plugin
install, dispatch a newly created general-purpose agent with the full text of
[roles/code-reviewer.md](roles/code-reviewer.md) (or
[roles/reviewer.md](roles/reviewer.md)) in its dispatch prompt.

```
round = 1
previously_fixed = validated_entry.previously_fixed || []
score_history = []

PREPARE
  - Validate entry fields, then seed `previously_fixed` from the validated entry value; use `[]` only when it is absent. Retain raw persisted history. For invalidated persisted 7.1, 7.2, or 8.0 packets, retain every aggregate_finding_id, source_finding_ids, and source_provenance entry while invalidating current result/delegation/snapshot/Pack/QA/plan/coverage refs. Before closure dispatch, normalize only records missing any canonical identity tuple field: preserve complete v6, 7.0, 7.1, 7.2, 8.0, and current tuples unchanged; for a partial v6/7.0 tuple, preserve a supplied aggregate_finding_id and fill only missing source_finding_ids with it and missing source_provenance with review_pass:persisted-v6-migration or review_pass:persisted-v7-0-migration. When the aggregate ID is absent, use the matching UTF-8 NFC(description)/SHA-256/collision rule and legacy-v6:<fixed_in_round>:<first-24-hex> or legacy-v7-0:<fixed_in_round>:<first-24-hex>, then fill only missing source_finding_ids and source_provenance. Invalidate persisted 6.0/7.0/7.1/7.2/8.0 score-tracking refs before rebuilding the fresh 10.0 batch.
  - Infer review mode before review or mutation. Report-only selects audit;
    in-scope authority selects review-fix. If unresolved, ask
    exactly: "Should I only report findings, or also implement and verify fixes?"
  - Standalone Spec Review on scope. Validate FIX_STEP entry_assertions before repair or mutation dispatch. On mismatch, run only in review-fix mode to repair evidence-backed must-fix and should-fix items. In audit, retain and stay read-only. Dispatch every planned read-only Reviewer pass with sanitized criteria; never expose the mismatch details to discovery siblings. Return it to the composing workflow for planning or approval when it changes scope, risk, or acceptance.
  - Workflow consumes current due-check evidence; no separate Spec agent runs (historical Spec PASS records stay readable). The final fresh acceptance review (`review_subject=acceptance`) solely owns request/plan/delivery reconciliation: its frozen batch assigns the spec obligations (missing acceptance criteria, extra scope, changed-files mismatch, verification mismatch) to `contract_and_test_oracle` or the light pass. Medium minimum is plan review plus a final batch at the canonical per-size count (medium 3). `no_build_scope` requires no fix required/occurred and no due selected/executable binding check. Any source fix requires current passed `evidence_ref`, never `not_applicable`.
  - Optional: before a batch the orchestrator may load `references/review-preflight.md` (added-line scan, baseline versus new failures). Its hits are orchestrator-only leads, never discovery-pass input.

while shared_progress_allows_work:
  Round 3+ requires a recorded `additional_round_reason` with new evidence.
  A score below the rubric threshold alone is insufficient to start round 3 or later.

  1. REVIEW
     - Freeze snapshot/manifest/identity; mutation invalidates. Rebuild persisted 6.0/7.0/7.1/7.2/8.0 under 10.0 before clean while retaining raw history and complete closure tuples. Load `references/review-batch.md` before batch planning.
     - Derive canonical discovery passes. Trivial/small light review uses one fresh `light_contract_and_runtime` pass covering both concerns (historical two-pass batches stay valid). Light review (trivial/small, `controller_intensity` light) records a compact result: fresh actor ID, native invocation ID, lowercase runtime (codex requires fork_turns=none), PASS or findings (stable id such as `light-1`, file/line, description), evidence refs and reviewed scope; its post-fix re-review by a different newly created reviewer receives the fixed findings as `{aggregate_finding_id, description}` rows and returns `closure_results` (`verified_closed`, `regressed` or `incomplete`) per `aggregate_finding_id`. It needs no batch plan, ledgers or 13-key fresh_dispatch unless persisted/executable admission, an Architecture Pack or expanded impact requires the structured path, which sets `topology.light_review` true. Plan review (`review_subject` plan) is one fresh `plan_coverage_and_feasibility` pass at any size and records the compact result unless the structured path is required: reviewer identity, PASS or findings rows `{aggregate_finding_id, file_line, description}`, `reviewed_scope`, request/plan coverage (`request_plan_reconciliation` field names) and, after a material plan fix, `closure_results` from a new fresh re-reviewer. Its structured path is one `topology.plan_review` pass; post-fix, one new pass with the closure ledger (historical multi-pass plan reviews stay readable). Trivial/small standard/strict keeps two passes. Medium+ keeps canonical >=2 sibling-blind passes. No self-review. Security/medium+ post-fix closure are additive, max six.
     - First resolve `reviewer_context` from `contracts/index.yaml`; use `lifecycle_reviewer_context` only when assigned_scope or coverage_obligations affect acquisition/readiness, active work, cancellation, collection/finalization, shutdown, owned resources, cleanup or retry; condition worker references identically; carry bounded selector before response; siblings are blind; only closure or a light/plan re-review gets ledger.
     - Load principles/rubric/triggered checklist sections. Medium+ returns Design Coherence evidence or `no concrete risk found`. Run a bounded independent capability search; carried Mapper evidence cannot satisfy review.
     - Dispatch every expected Reviewer. Security uses Code Reviewer with the `assistant-security` checklist/perspective; Reviewer return schema stays authoritative. Bind v10 returns to retained native fresh-dispatch authority (Codex fork_turns=none). Response repair shares the task guard. Rehash at barrier/final exit; wait for all expected responses and require terminal accounting/exact multiset closure. Response-backed completed/needs_context/blocked require one active response; timed_out/failed/invalidated may omit it only with typed failure evidence. Only `inspected_no_risk`/`finding` completes; `blocked`/`not_applicable` is incomplete.

  2. EVALUATE
     - Incomplete coverage -> `HAS_REMAINING_ITEMS`, never CLEAN/ISSUES_FIXED; history does not block replacement. Audit exits after one started terminal batch; retry exhaustion never starts another.
     - Complete aggregate exits if actionable items are absent; otherwise perform authorized fixes while the shared guard permits work or report remaining. Rubric never manufactures work.
     - On genuine shared semantic stagnation or material change, the orchestrator records pivot_restart_decision: preserve pivot_restart_signal and route the Pivot/Restart Decision Packet through the orchestrator with the retained guard and concrete unblock condition. Rubric and score diagnostics alone do not trigger this decision.
     - A finding disputed under `F_FINDING_CONFIRMATION` is never fixed in this review. The orchestrator records pivot_restart_decision with trigger `pivot`, selected_action `block_for_user` and reapproval_required true; it covers only the disputed findings. Fix, validate and closure-check the confirmed findings of the same round first, then exit through `ESCALATE_PIVOT_RESTART` with `HAS_REMAINING_ITEMS` and each disputed finding in `remaining_items`. A later user dismissal is recorded in its `reason_unresolved`; the result stays `HAS_REMAINING_ITEMS`.
     - When genuinely stalled, retain evidence and report the specific blocker and next useful action. A pivot/restart decision is required for a material scope, access, cost, risk or acceptance change under existing authority rules. An equivalent routine correction needs no repeated approval. Generic continuation cannot erase a stall. A validated material unblock permits only its bound newly feasible action, consumed once after all gates, without resetting count/history.

  3. FIX / VALIDATE
     - Validate FIX_STEP entry_assertions before source/test mutation or dispatch. Only review-fix repairs authorized evidence; record closure.
     - Confirm each finding before fixing it (`F_FINDING_CONFIRMATION`): read the cited code and confirm the failure mechanism at file:line. For a fix that disposes, releases, closes, unsubscribes, deletes or narrows an object or shared state, also record where the object is created, who else uses it and who owns its release; a container or scope releases the services it creates, so a consumer that receives one does not release it. For a finding that claims a third-party or platform version, package, API, language feature, command-line flag, model ID or configuration key does not exist or is missing from the version the project uses, is deprecated or removed, or is not the latest, also record the current source checked (lock file, installed SDK or package, package registry or vendor changelog) and the date it was checked; the cited line and remembered knowledge do not confirm it. When the mechanism holds but the suggested fix or the object it names is wrong, fix the confirmed mechanism and record the refuted part. A fix dispatch carries this confirmation. A refuted or unconfirmable finding gets no edit and no exact-edit packet; record the dispute and return it to the orchestrator.
     - Before mutation, enforce `F_REVIEW_VERIFICATION_SELECTION`.
     - For workflow-composed active TDD, return finding identities/provenance and unchanged context to Build per `F_REVIEW_VERIFICATION_SELECTION`; require completed cycle/checks before fresh Review. Preserve `previously_fixed`, source IDs/provenance, round, and `score_history`; incomplete remains `HAS_REMAINING_ITEMS`/blocked. Audit and inactive-TDD paths remain unchanged.
     - Standalone review-fix runs build and tests. Workflow-composed review runs every due selected check and applicable due/executable binding check; any source fix invalidates the batch and requires a current passed evidence reference before the next pass.

  4. NEXT ROUND
     - After round 1 fixes, start fresh round 2. Round 3+ needs new evidence. The round counts started review batches, not individual perspective passes, including incomplete or invalidated batches; the shared guard governs continuation.
```

With complete coverage: **No material findings within the reviewed scope and available evidence**. `CLEAN` is not proof.

When required, load `qa-evaluation-loop.md` before dispatching QAEvaluator. That reference owns the detailed QA algorithm. Rehash before QA; mutation requires validation, invalidation, and a fresh complete review batch before QA resumes, except exact snapshot digest equality. QA is the separate acceptance lane.
