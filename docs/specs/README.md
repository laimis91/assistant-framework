# Specifications

Use specifications for durable requirements and design rationale. Current executable contracts and inspected source establish implemented behavior. A proposal or frozen preparation record never proves implementation, approval, or model-quality benefit.

| Topic | Specification and retained evidence | Status and current owner |
|---|---|---|
| Canonical task packets | [Design baseline](conditional-task-packets/specification.md), [integration rationale](conditional-task-packets/main-integration-amendment.md), [preparation](conditional-task-packets/preparation.json), [source manifest](conditional-task-packets/source-manifest.json) | Historical preparation. Current protocol: [Workflow](../../skills/assistant-workflow/SKILL.md), its contracts and admission helper. |
| Candidate search | [Requirements](candidate-search.md) | Historical requirements, with optional tooling proposals. Current owners are linked in the specification. |
| Skill activation | [Requirements](skill-activation.md), [research](../research/skill-activation-research-2026-11-02.md) | Implemented for `deepseek-flash`, with candidate c1 adopted in `skills/`; see its Current state. Read before changing skill descriptions, activation evals or skill-routing instructions. Owners are named in the specification. |
| Framework value improvements | [Specification set S01–S11](framework-value-improvements/README.md), [research](../research/assistant-framework-value-assessment-2026-10-26.md) | Accepted by the user 2026-11-06. S01–S11 implemented and integrated (17 skills; S11 superseded 2026-11-17 by plugin marketplace packaging Slice E, held-out set refrozen 2026-11-12); live activation trials and behaviour eval runs recorded 2026-11-13; R-RUN-10 regression verdict and behaviour reruns recorded 2026-11-14. Read before implementing any slice. |
| Self-contained skills | [Requirements and slices A–D](self-contained-skills.md) | Accepted by the user 2026-11-16. Slice A merged; slices B–D implemented 2026-11-17 in one PR. Prerequisite for plugin marketplace packaging. |
| Plugin marketplace packaging | [Requirements and slices A–E](plugin-marketplace-packaging.md) | Implemented 2026-11-17 (slices A–E). The marketplace plugin is the only channel; R-MP-20 not done (`skills/` stays the source). Targeted eval and activation reruns recorded 2026-11-17; Codex app install verified 2026-11-18; chat upload still owed. |
| Contract test cleanup | [Requirements and slices A–D](contract-test-cleanup.md) | Accepted 2026-11-17; slices A–D implemented 2026-11-18 in one PR. Runtime of about 32 minutes accepted; the 126 proposed deletions removed and both kill-probe gaps given checks. Read before adding, removing or rewriting checks under `tests/p0-p4/`. |
| Design standard | [Requirements](design-for-variation.md) | Accepted by the user 2026-11-18 and implemented in `assistant-workflow` and `assistant-review`. Behavioural evaluation of the new eval cases owed (R-DV-8). Read before changing design, SOLID or pattern guidance in either skill. |
| Finding validation | [Requirements](finding-validation.md) | Accepted by the user 2026-12-04 and implemented in `assistant-review`, `assistant-workflow` and the writer and reviewer roles. A finding is confirmed against the code before it is fixed; a disputed finding goes to the user instead of becoming an edit. Read before changing review-fix, writer stop or lifetime-finding rules. |
| Research current-state claims | [Requirements](research-current-state-claims.md) | Accepted by the user 2026-12-07 and implemented in `assistant-research`. Answers about what is newest or best now check release channels, resolve in-scope leads and are dated. Behavioural evaluation not run. Read before changing research freshness or stopping rules. |
| Skill creator upstream sources | [Source manifest](assistant-skill-creator-refresh/source-manifest.json) | Frozen provenance from 2026-10-13, not a current freshness attestation. Current owner: [skill creator](../../skills/assistant-skill-creator/SKILL.md). |

## Maintaining specifications

For a feature or bug fix, find the relevant specification and verify its claims against the owning source and tests. Update durable requirements and the affected user/developer guide together. State intended versus implemented behavior explicitly; resolve a conflict with the accepted scope before presenting it as current behavior. When a topic has no specification, create one only for durable requirements worth maintaining and link it here. Keep detailed serialized contract rules with their existing source owner.

## Provenance migration

The conditional-task-packets and assistant-skill-creator-refresh bundles moved from `docs/plans/` to this directory. JSON payloads remain byte-for-byte historical evidence: their embedded old paths, baseline hashes, statuses and approval bindings refer to the original preparation. Do not resolve them as current task state, rewrite their identities, or treat them as executable admission. Development-only plan files and their original copies are local ignored material; Git history also retains the original snapshot. Candidate-search requirements were extracted from the two former BES phase plans; their task ordering and execution checklists stay local.

Return to the [documentation map](../README.md).
