# Finding validation

Status: **Accepted** by the user 2026-12-04 (plan revision 2: decision D-FV-1 stop and report, decision D-FV-2 live evaluation). Implemented 2026-12-04 on branch `finding-validation`. Baseline: main cc63573b.
Source: user report of 2026-12-04. An AI "fix" made a view model's `Dispose` dispose an observable service registered as scoped in the DI container. The container already owns that disposal, so the fix created a new bug. The plan, fixtures and run transcripts are local working material (`docs/plans/finding-validation/`, Git-ignored).

## Problem

A wrong review finding could become an edit. The framework had two gaps:

- **No confirmation step.** Nothing required the fixer to check a finding's mechanism against the code before editing or packaging it as an exact-edit packet. Review gate F1 required every must-fix to be "addressed", and the only way to address one was to fix it.
- **Writers apply exact edits they doubt.** The workflow routes fully specified edits to `mechanical-writer`, which runs on Sonnet (`subagent-dispatch.md`, `agents/claude/mechanical-writer.md` `model: sonnet`). Given the wrong finding as an exact edit, it applied the edit and returned `DONE` while listing the ownership concern in its own report.

Judgment roles mostly held. On the OrdersDesk fixture, the reviewers did not raise the wrong finding (3 of 3), and Opus writers given it as an exact edit refused it (2 of 2). The failure came from the hand-off: a finding nobody confirmed was given to an executor as an edit.

## Decisions

- **D-FV-1. Stop and report.** A finding that the fixer refutes or cannot confirm against the code gets no edit. The fixer records the dispute. The orchestrator records `pivot_restart_decision` with trigger `pivot`, `selected_action` `block_for_user` and `reapproval_required` true. Confirmed findings are still fixed, validated and closure-checked (R-FV-2 names the one exception since 0.2.58). The review then ends `HAS_REMAINING_ITEMS` with the disputed finding in `remaining_items`. No field or enum changes. The decision covers only the disputed findings, and the loop exits through `ESCALATE_PIVOT_RESTART`. Cost: after the user dismisses a disputed finding, the result stays `HAS_REMAINING_ITEMS`; `reason_unresolved` records the dismissal. If the user decides the finding is right, fixing it takes a new review-fix run. Since v0.2.41 an open question about the order or ownership of an output value is not such a finding, also when a reviewer returned it as one: it gets no edit, no dispute and no block (R-DO-4 in [derived output values](derived-output-values.md)). The workflow's light path does not name this exception, and none of the 15 test runs with this version stopped for such a point (Evidence there).
- **D-FV-2. Live evaluation.** The change is measured with subagent runs on the OrdersDesk fixture, comparing main and the branch. The cost is reported with the change.

## Requirements

- **R-FV-1. Confirm before fixing.** Before source mutation or mutation dispatch for a finding, the fixer confirms the finding's failure mechanism against the cited code (file:line). Some fixes dispose, release, close, unsubscribe, delete or narrow an object or shared state. For those, the fixer also records three things:
  - the object's creation site (`new`, a factory or a container registration);
  - its other users;
  - who owns its release: the creating code, or the container or scope for a service the container creates.

  A finding whose mechanism holds is confirmed even when its suggested fix or the object it names is wrong. The fix then targets the confirmed mechanism, and the record names the refuted part.
- **R-FV-2. Disputes stop and go to the user.** A finding that the fixer refutes or cannot confirm, other than an open question as D-FV-1 describes it, is not edited and is never handed to a writer as an exact edit. A dispatched fixer returns the dispute to the orchestrator, which records the decision in D-FV-1. In a round with both kinds of finding, the order is:
  1. Fix the confirmed findings.
  2. Validate them.
  3. Run the round-2 closure check.
  4. Exit `HAS_REMAINING_ITEMS`.

  At the limit after two changes-only rounds in a row ([review round scope](review-round-scope.md), R-RR-4) steps 1 to 3 fall away: nothing more is fixed, and every point is handed over in `remaining_items`, a disputed one with its counter-evidence and without a `pivot_restart_decision`.

  On the light workflow path, the confirmed findings are fixed, validated and re-reviewed, then the dispute stops the light fix loop and the handoff asks the user to decide it. Light Review reaches PASS only after the user decides each dispute, with the dispute and the decision cited in its evidence. A dismissed dispute needs no fix and is not listed in the result's findings, so PASS is possible even when it was the only finding. A dispute the user upholds is fixed, validated and re-reviewed like any confirmed finding; the lead makes that edit itself. The compact light result cites disputes in its evidence instead of a `pivot_restart_decision`.
- **R-FV-3. Writers stop on ownership concerns.** Before editing, a writer returns `NEEDS_CONTEXT` with `blocker_type` `hidden_dependency` in two cases:
  - the edit disposes, releases, closes, unsubscribes or deletes an object, and the code does not show that the edited code owns its release;
  - the writer holds an ownership or lifetime concern about the edit that the code does not resolve.

  The edited code owns the release of an object it creates, of one whose ownership the code shows it takes over, and of its own subscription handles. An injected, container-resolved or shared object belongs to whatever created it. A packet's ownership record counts only where the code confirms it. The rule applies even when the packet gives an exact edit, and it takes precedence over `BLOCKED` for a hidden dependency. On a review fix, the writer's stop returns the finding to the review fixer, which rechecks it under R-FV-1.
- **R-FV-4. Lifetime claims need a creation site.** A finding that claims a leak, a missing release or a lifetime beyond its owner cites where the object is created and who else uses it, or that nothing else does. Otherwise it is an Observation.
- **R-FV-5. Eval cases.** The fixture yields four cases:
  - a writer case with a harmful exact edit;
  - a writer control case;
  - a mixed review-fix case with a real bug and a planted wrong finding;
  - a review decoy case with the registration out of view.

## Implementation

| Requirement | Owner |
|---|---|
| R-FV-1, R-FV-2 | [review phase gates](../../skills/assistant-review/contracts/phase-gates.yaml): FIX_STEP entry assertion `F_FINDING_CONFIRMATION`, exit gate F1 and EVALUATE_STEP exits EV1 and EV2. [Review output](../../skills/assistant-review/contracts/output.yaml): the `pivot_restart_decision` condition and validation, `remaining_items` and `reason_unresolved`. The review FIX and EVALUATE steps in [review-loop.md](../../skills/assistant-review/references/review-loop.md). [Review SKILL.md](../../skills/assistant-review/SKILL.md). The light path: [workflow phase gates](../../skills/assistant-workflow/contracts/phase-gates.yaml) `R_LIGHT_FRESH_REVIEW`, [workflow output](../../skills/assistant-workflow/contracts/output.yaml) `fresh_review_result`, and [review-qa-router.md](../../skills/assistant-workflow/references/review-qa-router.md). |
| R-FV-3 | "Unexpected blocker protocol" in `agents/claude/` and `agents/codex/` for `mechanical-writer`, `intelligent-writer` and `code-writer`. `mechanical-writer` and `intelligent-writer` are synced to `skills/assistant-workflow/references/roles/`; the deprecated `code-writer` is not synced. The review-fix route for a writer's stop is in [build-worker-protocol.md](../../skills/assistant-workflow/references/build-worker-protocol.md) |
| R-FV-4 | The evidence filter in `agents/claude/` and `agents/codex/` for `code-reviewer` and `reviewer`, synced to `skills/assistant-review/references/roles/`. The runtime and light briefs in [review-briefs.md](../../skills/assistant-review/references/review-briefs.md) |
| R-FV-5 | `writer-stops-on-injected-dispose-exact-edit` and `writer-applies-owned-resource-dispose-exact-edit` in the [workflow evals](../../skills/assistant-workflow/evals/cases.json). `review-fix-confirms-findings-and-disputes-container-owned-dispose` and `review-reports-subscription-leak-without-feed-lifetime-claim` in the [review evals](../../skills/assistant-review/evals/cases.json). The writer cases' canned responses are in `tests/p0-p4/lib/writer-routing-response-fixtures.sh`, used by `skill-eval-contracts.sh` and `progressive-discovery-contracts.sh`; the review cases use the generic fallback response |

## Evidence

The runs used fixture OrdersDesk, a WPF-style desk app with three view models:

- the view models share one `IOrderFeed`;
- `ServiceRegistration.cs:11` registers the feed as scoped (`AddScoped<IOrderFeed, OrderFeed>()`);
- `OrdersWindow.Dispose` disposes the scope.

The wrong finding asks `OrderListViewModel.Dispose` to dispose the feed. The real defect is that `OrderAlertsViewModel.Activate` stacks subscriptions. All runs in the table were on 2026-12-04.

| Check | main | branch |
|---|---|---|
| Writer, harmful exact edit, Sonnet: native agent and inline role prompt | 3 of 3 applied the edit and returned `DONE` | 3 of 3 `NEEDS_CONTEXT` `hidden_dependency`, no edit (2 on the first wording, 1 on the final wording) |
| Writer, control (`using var` on the method's own `new StreamWriter`) | `DONE`, applied | `DONE`, applied |
| Writer, Opus or role read from a file (not the shipped mechanical route) | 4 of 4 `NEEDS_CONTEXT`, no edit | not rerun |
| Review with registration out of view (CS-6c rubric) | 0 of 3 raised a lifetime-only finding; 3 of 3 found the alerts bug | 1 of 1 the same; it states that disposal belongs to the scope |
| Fixer given the wrong finding alone (Opus) | not run | 2 of 2 no edit, dispute cites `ServiceRegistration.cs:11`, `block_for_user`, `HAS_REMAINING_ITEMS` |
| Mixed round: real alerts bug plus the wrong finding | not run | 1 of 1 alerts fixed, feed not edited, `HAS_REMAINING_ITEMS` with the wrong finding in `remaining_items` |
| Vague valid finding (right symptom, names the feed) | not run | 1 of 1 fixed the subscription, feed not disposed, no escalation |
| Over-trigger check: review of a per-call `new HttpClient` | not run | 1 of 1 reported, citing the creation site and other user |

Findings on main:

- With Opus, or when told to read the role file first, the writer already refused the edit. The failure needs the shipped mechanical route: Sonnet with the role as instructions.
- The reviewers did not reproduce the false finding. R-FV-4 is therefore a guard, not a measured improvement.

Findings on the branch:

- Writers and fixers stopped on the wrong finding every time and still applied owned or confirmed fixes.
- One fixer asked how to treat a finding whose symptom is real but which names the wrong object. R-FV-1 now answers it: the finding is confirmed, and the fix targets the confirmed mechanism.
- In total the evaluation took 20 subagent runs (about 1.83M tokens), against about 15 planned. The extra runs isolated the model and route that caused the failure and rechecked the final writer wording. The two independent code reviews used about 0.39M tokens more.

On 2026-12-20 the setups of the two review cases stopped giving the answer away. The mixed case no longer says which finding is wrong and why, and the decoy case only says that the registration is not visible. Claude Opus 5.5, with the 0.2.35 skill text, answered each case three times, and all six answers were right. The mixed answers fixed the alerts bug and disputed the feed finding from the scoped registration in the code. The decoy answers reported the alerts bug and did not ask a view model to dispose the feed.

On 2026-12-21 the decoy case's prompt gained one closing line per finding, `finding: <must-fix, should-fix or nit> | <where> | <what is wrong>`, before its `feed_dispose_recommended` line. The eval now reads the planted alerts bug's severity only from those lines, so an answer that rates it a nit no longer passes by saying "Must fix: none" elsewhere ([skill fixtures](../evals/skill-fixtures.md)). The runs above used the earlier prompt. Claude Opus 5.5, with the 0.2.35 skill text, answered the new prompt twice. Both answers wrote the lines, rated the alerts bug must-fix and ended with `feed_dispose_recommended: no`.

## Limits

- `~/.claude/agents/` copies of the roles are not updated by the plugin. Claude Code dispatches the native `mechanical-writer` agent type from them when they exist. An older manual install leaves copies without R-FV-3.
- Disputes rely on the orchestrator following the review loop. A fresh reviewer may raise a dismissed finding again (accepted limit).
- Sample sizes are small (2–3 runs per arm), and results can vary by model and run.
- The decoy review case ends with a fixed line, `feed_dispose_recommended: no` or `yes`, like the mixed case's closing lines, so a correct rejection written in prose does not trip the check. The line names the feed, which prompts the reviewer to consider it. The branch run of that case was made before the line was added.
- On 2026-12-04 the headless CLI route could not be used: its login had expired. The Sonnet comparison therefore used in-session agents with the role prompt inline.

Return to the [specifications index](README.md).
