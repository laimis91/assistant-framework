# Harness Design Guide

Design guide for the Assistant Framework harness controller: the planning,
artifact, review, QA, trace/replay, and recovery layer used for long-running
agent workflows.

**Reference:** [Anthropic Engineering - Harness Design for Long-Running Apps](https://www.anthropic.com/engineering/harness-design-long-running-apps)

---

## Core Concept

A harness lets one orchestration session coordinate specialized roles without
letting any role quietly absorb every responsibility. The current framework is a
controller, not a fixed role recipe:

1. **Define done before Build** with an accepted Done Contract.
2. **Select the controller shape** with a Harness Recipe.
3. **Carry state as artifacts** through run-state, trace, replay, and typed refs.
4. **Separate implementation, code review, and QA acceptance** into distinct
   responsibilities.
5. **Detect drift and stagnation** and route pivots/restarts through an explicit
   decision artifact.

The smallest useful harness still keeps these concerns distinct. Small tasks can
take a lightweight path, but medium+ harness-capable work must not enter Build
without the controller artifacts that make recovery and review possible.

---

## Pre-Build Controller

### Done Contract

The Done Contract defines what "finished" means before implementation starts.
It is required for medium+ harness-capable work and contains:

- `done_when`: observable outcomes that prove completion
- `not_done_when`: states that must block completion
- `verification`: commands, inspections, review, QA, or manual evidence needed
- `owner_consumer`: owner and downstream consumer of the artifact or behavior
- `acceptance_criteria`: binary criteria from the user, plan, or slice scope
- `debate_record`: at least two perspectives considered before acceptance
- `accepted_by`: user, orchestrator, or approved plan reference

When `subagent_execution_mode=delegated`, the debate should use relevant
subagent perspectives such as Architect, Builder/Tester, Code Reviewer, QA
Evaluator, Security, Docs, or Product. Direct main work records which
role-equivalent perspectives were used; they never replace required independent
review. The debate cannot add scope; scope changes return to Plan.

### Harness Recipe

The Harness Recipe selects the controller shape from the current
task/model/risk/context profile. It is short routing metadata, not another plan.

Required profile fields:

- `task_profile`: task type, size, slice count, TDD/debugging needs
- `model_profile`: agent/model constraints, delegation mode, tool limits
- `risk_profile`: risk tier, safety gates, review depth, rollback needs
- `context_profile`: exact context, summarized context, omitted/deferred
  context, and trace/replay need

Required recipe fields:

- `selected_recipe`
- `recipe_rationale`
- `required_artifacts`
- `corrective_action`

Recipes normally fall into lightweight guarded, slice-sequential,
review-intensive, or trace/replay-ready variants. If the recipe stops matching
the task during Build, record `>> PLAN DEVIATION DETECTED`, repair the recipe,
and seek re-approval when files, behavior, scope, risk, verification, or
acceptance criteria change.

---

## Runtime Artifacts

Harness artifacts live in the task journal or equivalent carried-forward state.
They are recovery artifacts, not ceremony.

| Artifact | Purpose |
|---|---|
| Harness Run State | Current phase, slice, status, blockers, last verification, next action, recovery pointer |
| Trace Ledger | Ordered agent events, decisions, verification results, deviations, blockers, and artifact refs |
| Replay Packet | Minimum continuation packet after compaction, handoff, failure, or restart |
| Artifact Reference Ledger | Typed refs that let producers and consumers validate artifact location, schema, and freshness |
| Pivot/Restart Decision | Orchestrator-owned recovery decision when the active loop or handoff stops making safe progress |

### Typed Artifact References

When an artifact crosses an agent boundary, pass it as a typed Artifact
Reference instead of a loose string:

- `artifact_id`
- `artifact_type`
- `producer`
- `consumer`
- `location_ref`
- `schema_or_contract`
- `validation_status`
- `summary`

Use typed refs for Done Contract, Harness Recipe, Harness Run State, Trace
Ledger, Replay Packet, Pivot/Restart Decision, task packets, changed files,
verification evidence, review results, QA results, and plan deviations.
Producers create or update refs; consumers validate `schema_or_contract` and
`validation_status` before relying on them.

---

## Role Separation

The controller separates implementation, verification, code review, and QA
responsibilities:

| Role | Responsibility | Writes Source? |
|---|---|---|
| Code Writer | Owns selected tests, fixtures, snapshots, helpers, test/build configuration and implementation; reports blockers without broadening scope | Yes |
| Builder/Tester | Runs builds, tests, and verification; requests Code Writer fixes for production failures | Only designated generated outputs/evidence logs; no authored source/tests/fixtures/snapshots/build configuration |
| Code Reviewer | Reviews code defects, security, architecture, test coverage, and structural code risk | No |
| QA Evaluator | Evaluates Done Contract, acceptance criteria, verification evidence, final readiness, and scoped domain quality | No |

`reviewer` remains a compatibility route for older handoffs, but new code review
dispatches should use `code-reviewer`. QA Evaluator does not replace Code
Reviewer; QA findings are about acceptance and evidence, not general code
quality. Code Reviewer and QA Evaluator evidence stay separate, and both come
from newly created fresh-context agents; direct fallback cannot supply either.

### Conditional Domain Rubrics

QA loads `skills/assistant-review/references/domain-rubrics.md` only when the
Done Contract, acceptance criteria, `domain_context`, or explicit `rubric_refs`
scope UI/visual, product, UX, docs, DX, or domain craft quality. When no domain
rubric is scoped, QA records domain quality as not applicable instead of
inventing subjective bars.

---

## Review And QA Loops

Code review and QA share the task-level three-consecutive-unproductive-cycle guard. Productive rounds have no cumulative ceiling, except that a code review ends after two changes-only rounds in a row that found only should-fix points ([review round scope](specs/review-round-scope.md)).

```text
round = 1
previously_fixed = []
score_history = []

while shared_progress_allows_work:
  REVIEW   -> fresh Code Reviewer with diff and acceptance context; prior fixes only for the closure check, a light or plan re-review, or a changes-only round
  DECIDE   -> current acceptance/findings and shared semantic progress; scores diagnostic
  FIX      -> Code Writer fixes actionable findings when REFINE
  VERIFY   -> Builder/Tester records build/test evidence
  round += 1
```

QA runs after build/test evidence and Code Reviewer evidence exist:

```text
round = 1
previously_failed_acceptance_items = []
score_progression = []

while shared_progress_allows_work:
  EVALUATE -> QA Evaluator checks Done Contract, criteria, evidence, domain scope
  SCORE    -> qa_scorecard and score_entry
  DECIDE   -> accepted, accepted_with_concerns, rejected, or blocked
  FIX/EXIT -> return failed acceptance items to Build, or exit with final result
  round += 1
```

The shared guard records completed evidence before later blockers. Acceptance
failures and incomplete coverage remain explicit at every positive ordinal.

### Finding Filter

Review and QA findings must have concrete evidence and direct impact:

| Ordinal | Blocking bar |
|---|---|
| Every positive round | Evidence-backed must-fix/should-fix and scoped acceptance failures with stable confidence standards |

Speculative concerns stay non-blocking unless evidence connects them to
correctness, security, architecture, test reliability, or acceptance criteria.

---

## Drift, Stagnation, And Pivot/Restart

The controller tracks score progression and finding counts so rising scores do
not mask stale or worsening output.

| Signal | Meaning | Controller Response |
|---|---|---|
| GENUINE | Score improves and finding count decreases | Record the diagnostic; apply the shared guard and current acceptance gates |
| SUSPICIOUS | Score jumps sharply while findings drop | Inspect supporting evidence under the same guard and acceptance gates |
| DRIFT | Score improves while findings stay flat or rise | Inspect evidence and evaluator context; the label grants no reset |
| REGRESSION | Score drops | Investigate acceptance losses; score movement grants no pivot |
| STAGNATION | Findings remain across repeated unchanged scores | Assess semantic evidence under the shared guard; unchanged scores establish no stall |

Only evidenced shared semantic guard stagnation, an applicable material change
including a source-backed domain pivot, or a genuine existing blocker requires
recovery. Score labels alone do not require a decision, reset the evaluator, or
pause productive work.

The orchestrator owns `pivot_restart_decision`. It records the trigger, evidence,
affected slice or round, options considered, selected action, reapproval need,
next agent, recovery pointer, and exact next action. After the decision, update
Harness Run State, append a trace entry, refresh Replay Packet, and update the
Artifact Reference Ledger.

### Code Writer Blocker Routing

Code Writer must report unexpected blockers instead of patching around them.
Controller routing:

- `legacy_code_bug` or `broken_baseline` -> assistant-debugging before another
  implementation attempt
- `hidden_dependency` -> Explorer or Code Mapper refresh
- `missing_contract` or `stale_plan` -> Architect or Plan repair
- `scope_conflict` -> replan and reapproval when scope changes
- `tool_environment` or `permission_policy` -> environment fix, permission
  request, or BLOCKED with evidence
- `tdd_red_missing` -> return to TDD RED evidence before production code is
  accepted

Evidenced shared semantic guard stagnation, an applicable material change including
a source-backed domain pivot, genuine Code Writer or verification blockers, and
stale task packets route through the same Pivot/Restart Controller before dependent
corrective work. Score labels alone do not require a decision, reset the evaluator,
or pause productive work.

---

## Gate Enforcement

The current enforcement path is:

- `assistant-workflow` loads `references/harness-controller.md` only for
  medium+ harness-capable work.
- Workflow contracts require Done Contract and Harness Recipe before Build.
- Task journal templates carry Harness Run State, Trace Ledger, Replay Packet,
  Pivot/Restart Decision, and Artifact Reference Ledger sections.
- The orchestrator evaluates the applicable phase-gate assertions at each
  transition and records the evidence in the task journal or carried-forward
  completion packet.
- Independent review verifies plan approval, review, rubric/score, and final
  result completion before handoff. Metrics remain optional and non-blocking.

---

## Quick Reference: Framework Files

| Component | Key Files |
|---|---|
| Harness controller reference | `skills/assistant-workflow/references/harness-controller.md` |
| Workflow phase execution | `skills/assistant-workflow/references/phases.md` |
| Task journal template | `skills/assistant-workflow/references/task-journal-template.md` |
| Workflow contracts | `skills/assistant-workflow/contracts/{input,output,phase-gates,handoffs}.yaml` |
| Code review loop | `skills/assistant-review/SKILL.md` |
| QA loop | `skills/assistant-review/references/qa-evaluation-loop.md` |
| Domain rubrics | `skills/assistant-review/references/domain-rubrics.md` |
| Review rubric and score tracking | `skills/assistant-review/references/{review-rubric,score-tracking}.md` |
| Code Reviewer agents | `agents/{claude,codex}/code-reviewer.*` |
| QA Evaluator agents | `agents/{claude,codex}/qa-evaluator.*` |
| Framework contract tests | `tests/test-p0-p4-contracts.sh` |
| Contract design guide | `docs/skill-contract-design-guide.md` |
