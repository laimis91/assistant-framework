# Review result compatibility

Load only for persisted pre-v10 review results. Current v10 field definitions and
migration validation remain authoritative in `contracts/input.yaml` and
`contracts/handoffs.yaml`.

Invalidate persisted 6.0/7.0/7.1/7.2/8.0 result, delegation, snapshot, Pack, QA, plan,
and coverage references. Rebuild a fresh rehashed v10 snapshot and complete review
before CLEAN/ISSUES_FIXED. Preserve raw history, recoverable selected design,
rationale, viable alternatives/dispositions, and complete closure identity tuples.
For partial tuples use the exact version-specific fill/ID/collision rules in the
input contract; never recompute supplied aggregate IDs or substitute old evidence
for a new batch. Historical failures do not permanently block a later complete
replacement batch, but every current expected pass needs terminal accounting.

Persisted v8 results remain v8 historical evidence. Rebuild current snapshot/coverage under v10 before a current clean claim, preserving closure identities and findings. Old cap exhaustion alone is no longer a blocker; missing progress history remains an explicit gap.

Explicit historical v9 records retain their original native binding and labels.
Migration 9.0 to 10.0: current producers never emit `direct_fallback`,
`delegation_opted_out` or review `not_required`; those enum values stay readable
only on records that explicitly declare 9.0 with the original binding.
They remain readable and deduplicable; a new current review requires fresh v10
authority rather than relabelling retained evidence.
Migration 10.0 to 11.0: the change-impact evidence pointer changed
(`validator_result_ref` became `checklist_result_ref`; see
[change-impact.md](change-impact.md#older-packets)). Later 11.0 releases added
values (scope `branch`, round reason `incomplete_coverage`, first score label
`NOT_APPLICABLE`), and made two meanings stricter for new records: `clean` and `DONE`
mean no findings at all, and score labels follow the order in
[score-tracking.md](score-tracking.md). They also let an open question that a reviewer
returned as a finding be recorded as `observation`
([review-principles.md](review-principles.md)). Since 0.2.53 a reviewer returns
`semantic_contract_checks` for every skill or agent-instruction change, whether or not
the dispatch selected it. Since 0.2.55 a compact return and record also carry
`remarks`, empty when there are none, and `nits` descriptions end with the reason.
Since 0.2.56 severities follow what goes wrong and the lead can raise a remark to a
finding ([brief-rules.md](brief-rules.md)). Records already written stay valid with the
labels they carry; do not check them again against the newer wording. For
`semantic_contract_checks` this covers only a review known to be finished before 0.2.53;
treat one of unknown age as current: it needs a new review with the checks. A 10.0 snapshot, review
result or authority stays current; 10.0 references in the older migration steps
above mean "10.0 or later".
Migration 11.0 to 12.0: a later round can be a changes-only one
([review-loop.md](review-loop.md)). New values are `topology.fix_review` with
`base_batch_id` and `base_scope_manifest`, the perspective
`changes_since_whole_round` and the round reason `person_request`; only a 12.0 record
carries them. A complete earlier batch keeps the findings that were fixed after it. A finished batch
that a later merge marked `invalidated` keeps its coverage and
`aggregate_rubric_recomputed: true`. An
11.0 record stays valid as written, and nothing in it is checked again. That is about
the record. A Workflow task that resumes with a saved 11.0 result still runs the review
again, by its own rule for a changed review version.
