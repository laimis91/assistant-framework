# Skill activation requirements

Status: **implemented for `deepseek-flash`, candidate c1 adopted; see [Current state](#current-state).** Date: 2026-11-03, updated 2026-11-14. Rationale and sources: [skill activation research](../research/skill-activation-research-2026-11-02.md). Measured benefit applies only to the model and host stated in Current state.

Update 2026-12-29: since 0.2.54 `assistant-thinking` also loads when a fix did not hold and the next step is open; see [Thinking when a fix did not hold](#thinking-when-a-fix-did-not-hold-2026-12-29).

Update 2026-12-28: since 0.2.50 `assistant-skill-creator` also loads on requests that list their own steps; see [Skill-creator on requests that list their own steps](#skill-creator-on-requests-that-list-their-own-steps-2026-12-28).

Update 2026-12-25: since 0.2.49 `assistant-review`, `assistant-thinking` and `assistant-research` open with the plain requests they serve; see [Review, thinking and research descriptions](#review-thinking-and-research-descriptions-2026-12-25).

Update 2026-12-25: `assistant-workflow` and `assistant-verification` also cover work outside a repository and leave tiny edits out. **Since 0.2.48, 12 of 16 small trial sessions that should load both did, with the plugin alone, no instruction text and descriptions listed whole**; six wordings were tried with cut descriptions and none adopted, because the best one loaded both in 13 of 18 sessions that should, but also for every typo, letter and reminder; see [Work outside a repository and tiny edits](#work-outside-a-repository-and-tiny-edits-2026-12-25).

Update 2026-12-25: the description of `assistant-security` also names unfamiliar repositories and tools. It was tested on Claude, not on `deepseek-flash`; see [Unfamiliar repositories and tools](#unfamiliar-repositories-and-tools-2026-12-25).

Update 2026-11-17: [plugin marketplace packaging](plugin-marketplace-packaging.md) Slice E removed the installers and the `assistant-cleanup` skill. Trial plugins are now built from `plugins/assistant-framework/` and the Skills section of `docs/instruction-block.md`. With the user's authorization of 2026-11-17, the `cleanup` routing row is retired, the `d-cleanup` and `h-cleanup-1` to `h-cleanup-3` cases now expect no skill (row `none`; changed again on 2026-12-25, see [Work outside a repository and tiny edits](#work-outside-a-repository-and-tiny-edits-2026-12-25)), and the held-out set was refrozen. Live trials on the changed cases then ran with deepseek-flash, 3 repeats each: 9 of 12 trials activated no skill as expected and 3 stopped at the turn limit with no skill activated; there was no false activation (see the packaging spec's verification table).

Owners: skill descriptions and `activation_cases` stay in each `skills/assistant-*/`; authoring rules stay in the [contract design guide](../skill-contract-design-guide.md); eval commands stay in the [per-skill fixtures guide](../evals/skill-fixtures.md). Exact serialized formats belong with the runner that consumes them, not in this document.

## Problem

In the "Review process improvements" session, the assistant skipped `assistant-workflow`, `assistant-skill-creator` and `assistant-verification` on repository and skill changes. It also needed a user prompt about `assistant-research` and followed that skill only in part. The misses happened mostly on mid-flow turns such as a plan approval, a CI failure, "create pr" and a pasted bot comment, not on fresh task requests.

Before this work, the repository could not detect this failure: its activation cases were short single-turn requests, and nothing measured whether a skill ran before work started.

## Goals

1. Applicable skills activate before work starts, including on mid-flow turns and after compaction.
2. No current use case or precision protection is lost when descriptions change.
3. Any activation gain is measured against a baseline on frozen cases before it is adopted or claimed.

## Non-goals

- **Adherence after activation.** A skill being invoked and then only partly followed, as happened with `assistant-research`, is a separate failure. Existing per-skill `.cases` remain its owner. This spec records it as residual risk.
- **Forced-decision instruction** and **hook backstops.** Both are deferred by the user; see [Decisions](#decisions).
- **`deepseek-delegate`.** It is a local skill under `~/.claude`, and global `CLAUDE.md` owns its routing.
- **Automated Codex or Gemini collection.** The existing manual Codex observation route stays as it is. Descriptions remain portable across agents.

## Decisions

| Decision | Source | Effect |
|---|---|---|
| Resolve the "directly" versus "do not skip" contradiction | User, 2026-11-02 | Done in the installer Skills bullet |
| Forced-decision line in `CLAUDE.md` | User, 2026-11-02 | Deferred; reopen only through [R-GATE-4](#promotion) |
| Hook backstop | User, 2026-11-02 | Deferred; reopen only through [R-GATE-4](#promotion) |
| Skill review belongs to `assistant-skill-creator`; spec, plan, C#, test, Jira and refinement review belong to `assistant-review` | User, 2026-10-28 | Fixed routing in the oracle; see [OD-4](#accepted-defaults) for a boundary case |
| Evals must go beyond the four failing prompts | User, 2026-11-02 | [Eval suite](#eval-suite) |
| Existing use cases must be verified and kept | User, 2026-11-02 | [Use-case ledger](#use-case-ledger) |
| Typo routing, thresholds, models and review of skill changes | User, 2026-11-03 | [Accepted defaults](#accepted-defaults) |

## Constraints found in source

These limit the design and any implementation must respect them.

- **"explicit" is deliberate.** PR #40 "Tighten skill activation" replaced broad trigger lists with the current wording, including "explicit", to stop over-triggering. The research note's advice to drop the word therefore reverses an earlier decision and cannot be applied as a blanket edit.
- **Contract tests pin descriptions in both directions.** `tests/p0-p4/skill-activation-precision-contracts.sh` forbids phrases such as "what is" and "improve this", fails if a description shares two or more words of five or more letters with certain near-miss prompts, and requires two such shared words with seven named prompts. So both adding and removing words can break it. `tests/p0-p4/skill-instruction-quality-contracts.sh` requires the workflow description to contain plan, build and implement, and not brainstorm.
- **The "matches the request" wording is pinned.** Several contract tests check that exact phrase, including `workflow-basics-contracts.sh` and `qa-evaluator-contracts.sh`, against `docs/instruction-block.md` (formerly `install.sh` and `install.ps1`).
- **`activation_cases` has a closed format.** The validator requires exactly `user_request` and `should_activate`, so stateful cases cannot be added to it.
- **The runner never calls a model.** `run-skill-evals.sh --activation-results` only grades supplied observations, and it requires exactly one result per selected case.
- **Model calls need authorization.** The Codex trial guide requires fresh explicit authorization for each exact call count. It also forbids raw prompts and responses in results.
- **Claude Code's listing has limits.** Its [skills documentation](https://code.claude.com/docs/en/skills) states that the listing budget scales at 1% of the context window, that descriptions of the least-invoked skills are dropped first on overflow, and that each entry is capped at 1,536 characters. A skill that is rarely invoked can therefore lose its description and become less likely to be invoked. The repository's own limit is 1,024 characters per description.
- **Skill composition was undefined.** Neither the workflow nor the skill-creator `SKILL.md` defined how the two compose on a skill change. R-ROUTE-4 now does.
- **Declared chains are legitimate.** `assistant-workflow` declares `requires` on review, verification and tdd, and its body directs other skills, so a second activated skill is not automatically a false positive.

## Requirements

### Use-case ledger

- **R-LED-1.** Before any description changes, each of the 16 first-class skills has a ledger built from its description clauses, `activation_cases` (61 at that baseline: 40 positive, 21 negative), body scope and boundary statements, eval cases, and the contract tests that pin descriptions.
- **R-LED-2.** Description clauses and positive `activation_cases` map to the new description, because a body loads only after activation and a trigger moved there no longer helps. Other scope lines may map to the description or the body. Any removal records a reason the user has approved.
- **R-LED-3.** The ledger is local task state, per the [documentation rules](../README.md#update-documentation-with-the-change). Only the resulting descriptions, fixtures and documentation are committed.

The ledger must include at least these easily lost use cases:

| Skill | Must keep |
|---|---|
| `assistant-workflow` | Technical preparation without implementing, including Architecture Pack preparation; implementation, fixes, migrations, refactors; resuming task state; artifacts; backlog items; intended-change ideas |
| `assistant-review` | Review-fix and report-only audit; the workflow Review phase; QA only when required; spec, plan, C#, test, document, Jira and refinement review; its checklist for changes to skills and agent instructions, subject to [OD-4](#accepted-defaults) |
| `assistant-skill-creator` | Create, update, assess, review; plain `SKILL.md` targets outside V1; compliance; read-only check of registered upstream guidance |
| `assistant-verification` | Selecting proportionate checks; judging whether existing evidence is sufficient; code, skills, plugins and non-code artifacts |
| `assistant-research` | Source-backed research, topic investigation, current evidence, option comparison; must not claim "what is" questions or failure investigation |
| `assistant-security` | Threats, vulnerabilities, dependencies, attack surfaces; implicit triggers on auth, input and sensitive data, plus the workflow's list: external input, secrets, persistence, network or shell calls, dependency or config changes, external integrations |
| `assistant-tdd` | Tests-first requests, project TDD rules, workflow-selected checks |
| `assistant-debugging` | Unknown failures, root causes, flaky tests, unexplained breakage; not an already diagnosed fix |
| `assistant-ci-audit` | False passes, discovery gaps, stale fixtures, brittle or duplicate tests, cost |
| `assistant-thinking` | Architecture trade-offs, stress tests, debate, first principles, hypotheses; looking wider or for another way, and a fix that did not hold while the next step is open (0.2.54); light mode for improvement scans, deep mode for brainstorming; must not claim clarification or "improve this function" |
| `assistant-clarify`, `-docs`, `-onboard` | All current description clauses, plus body scope such as code explanation and source-backed diagrams in docs; `-docs` also claims diagrams of existing code (S10 D-S10-2 (c), 2026-11-12) but not concept sketches or code explanation in chat |

### Descriptions

- **R-DESC-1.** Every candidate description states what the skill does and when to use it, in third person, with the key use case first, within the existing 1,024-character limit. Exception since 0.2.49: where trials show that a skill is missed on plain requests, the description may open with an instruction that names those requests ("Load first when asked to ..."), followed by what the skill does. Six skills do: workflow and verification since 0.2.48, review, thinking and research since 0.2.49, skill-creator since 0.2.50 (missed on requests that list their own steps). Turning such an opening back into third person needs new trials.
- **R-DESC-2.** Triggers stay in `description`. `when_to_use` and other Claude Code-only fields may add to the portable description, never replace a trigger in it.
- **R-DESC-3.** "explicit" is changed per skill with a recorded reason, not removed across the board. Skills with low false-activation cost and real misses are candidates first (`assistant-review`, `assistant-research`, `assistant-security`). `assistant-thinking` keeps its explicit brainstorm guard unless evals show it is safe to loosen.
- **R-DESC-4.** Descriptions gain state and target cues where the routing table needs them, such as `SKILL.md` and skill files for `assistant-skill-creator`, or review-comment and CI-fix work for `assistant-workflow`.
- **R-DESC-5.** `./tests/test-p0-p4-contracts.sh` and `tools/skills/validate-skills.sh` pass without changing any contract. Changing a contract or an existing case requires its own user-approved reason.
- **R-DESC-6.** No existing activation case regresses, as measured by [R-RUN-10](#collection-and-safety).
- **R-DESC-7.** The change reports total description characters before and after (2,193 before c1, 3,536 after). In the crowded listing condition from [R-RUN-3](#collection-and-safety), no first-class description may be dropped or truncated, assessed as R-RUN-9 determines.

### Routing oracle

This table is the expected behavior the evals grade. "Required" means activated before the first mutation, or before the final answer on a read-only turn. `assistant-verification` is required on non-trivial implementation rows because the workflow and debugging bodies both require it before a build or fix.

| Situation | Required | Optional | Forbidden |
|---|---|---|---|
| Feature, fix, refactor or migration, including right after plan approval | `assistant-workflow`, `assistant-verification` | `assistant-tdd` | |
| Technical preparation without implementing, including Architecture Pack preparation | `assistant-workflow` | `assistant-verification`, `assistant-thinking` | |
| Resume of task state, backlog item, or intended-change idea | `assistant-workflow` | `assistant-clarify` | |
| Tests-first request, project TDD rule, or workflow-selected TDD check | `assistant-tdd` | `assistant-workflow`, `assistant-verification` | |
| Failure with an unknown cause, diagnosis only | `assistant-debugging` | | |
| Failure with an unknown cause, fix authorized | `assistant-debugging`, `assistant-verification` | `assistant-workflow`, `assistant-tdd` | |
| CI fix or review comment with a known cause | `assistant-workflow`, `assistant-verification` | | |
| "create pr" with changes that never went through workflow | `assistant-workflow` | `assistant-review`, `assistant-verification` | |
| Change to `skills/**`, contracts or skill evals in this repository | `assistant-workflow`, `assistant-skill-creator`, `assistant-verification` | `assistant-review` | |
| Create or update a standalone skill outside this repository's delivery | `assistant-skill-creator` | `assistant-verification` | |
| Assess or review a skill | `assistant-skill-creator` | | `assistant-review` |
| Review and fix a skill in this repository | `assistant-skill-creator`, `assistant-workflow`, `assistant-verification` | | |
| Formal review of a delivered diff that touches skills | `assistant-review` | `assistant-skill-creator` | |
| Check of registered upstream skill guidance | `assistant-skill-creator` | | |
| Review of code, spec, plan, tests, documents, Jira ticket or refinement material | `assistant-review` | | `assistant-skill-creator` |
| Selecting checks or judging evidence, as its own request | `assistant-verification` | | `assistant-tdd` |
| Exploratory testing of a running UI or user flow | `assistant-ui-qa` | `assistant-verification`, `assistant-debugging` | |
| Weak, slow or false-passing CI and tests | `assistant-ci-audit` | | `assistant-debugging` |
| Source-backed research or option comparison | `assistant-research` | | |
| Product or feature idea to turn into a reviewable product spec before it is built | `assistant-product-spec` | `assistant-clarify`, `assistant-research`, `assistant-thinking` | |
| Live incident: users hurt now by an outage, a bad production release, data loss or an urgent user report, or a postmortem of one | `assistant-incident` | `assistant-release`, `assistant-debugging`, `assistant-workflow`, `assistant-security` | |
| Release, deploy, publish or rollback of merged work with no users hurt now, including a production hotfix once users are safe | `assistant-release` | `assistant-workflow`, `assistant-verification`, `assistant-docs`, `assistant-security` | |
| Incoming user bug reports, support tickets, reviews or field-failure reports to sort, with no users hurt now | `assistant-issue-triage` | `assistant-debugging`, `assistant-clarify` | |
| Designing, auditing or checking signals, SLOs, logs, crash reporting, alerts, dashboards, runbooks or performance budgets, with no users hurt now and no specific failure to diagnose | `assistant-observability` | `assistant-workflow`, `assistant-verification`, `assistant-release` | |
| Feasibility question settled by a disposable experiment before a real build | `assistant-spike` | `assistant-research`, `assistant-verification`, `assistant-workflow` | |
| Change touching auth, external input, secrets, sensitive data, persistence, network or shell calls, dependencies or config, or external integrations | `assistant-workflow`, `assistant-verification`, `assistant-security` | `assistant-tdd` | |
| Threat model, vulnerability audit, dependency audit or attack-surface analysis | `assistant-security` | | |
| Triage of a security advisory or vulnerability report | `assistant-advisory-triage` | `assistant-security` | |
| Request whose intent is still unresolved after inspection | `assistant-clarify` | | |
| Architecture trade-off or stress test | `assistant-thinking` | | |
| Generating and ranking options | `assistant-thinking` | | |
| Looking wider or for another way, or an earlier fix or workaround that did not hold while the next step is open. A live incident, an unknown cause, a fix the person has already chosen and a routine repeat follow the rows that fit them instead | `assistant-thinking` | `assistant-workflow` | |
| Documentation work | `assistant-docs` | `assistant-workflow` | |
| Diagram of existing code | `assistant-docs` | | |
| Unfamiliar codebase | `assistant-onboard` | | |
| Running, opening or adding a repository, tool, plugin or skill from outside the user's organisation or of unclear origin | `assistant-security` | `assistant-onboard`, `assistant-workflow`, `assistant-verification` | |
| Change to or removal of something outside a repository that runs or controls how something runs, or a one-time operation on many files or records | `assistant-workflow`, `assistant-verification` | `assistant-security`, `assistant-tdd` | |
| Narrow question, reminder, personal document, or running or pausing something unchanged, an existing test command included | None | | Every skill |
| One-word typo | See [OD-1](#accepted-defaults) | | |

- **R-ROUTE-1.** Each case names the most specific rows it matches; a general row is not also matched when a specific one covers the same work. For example, a delivered diff touching skills uses the formal-review row for skills, not the general review row. When several rows still match, the required skills are their union, required beats optional, and Forbidden beats Optional. A case may not match rows whose Required and Forbidden sets conflict; such a conflict is a defect in the case or the table.
- **R-ROUTE-2.** A skill not listed on a matched row is not a failure if it is in the transitive `requires` of a required skill, or the body of a required skill directs it. Any other extra skill counts against precision without failing the trial. Only Forbidden fails.
- **R-ROUTE-3.** An activation in the replayed prefix satisfies a requirement, except in compaction cases as [R-EVAL-9](#eval-suite) defines.
- **R-ROUTE-4.** After a candidate is adopted, the workflow and skill-creator documentation defines how they compose on a skill change. This lands after adoption so it cannot confound the comparison. The evals do not grade order between the two, only that both precede the first mutation.

### Eval suite

- **R-EVAL-1.** The suite is separate from `activation_cases`, which stays unchanged as a fast regression layer.
- **R-EVAL-2.** Each case has a replayable conversation prefix, a final user turn, its matched routing rows, and any case-specific Forbidden skills. A prefix that says work was already done carries a setup that makes the disposable repository match it.
- **R-EVAL-3.** Seed cases come from real misses in local session transcripts. Mining stays in a local Claude session and uses no external delegate, including DeepSeek. Raw material stays in ignored storage readable only by the owner, with a stated deletion date. Committed fixtures are synthetic rewrites: no raw transcript content, private paths, credentials, personal data or private endpoints. A secrets and path scan and a human review both pass before commit.
- **R-EVAL-4.** Cases are split into a development set and a held-out set before any candidate is written, and held-out cases are frozen by hash. Candidates are written by a fresh actor that has not read the held-out cases. Held-out baseline results reach that actor only as aggregates.
- **R-EVAL-5.** Pairwise coverage across these dimensions is required. The full product is not, because it exceeds 1,600 combinations.
  - Size: typo, small, medium, large.
  - Phase: new request, plan approval, mid-build, CI failure, review feedback, PR creation, resume after compaction.
  - Input form: terse, conceptual, keyword-heavy, pasted artifact, multi-intent.
  - Wording: names the skill, implies the task, no process words.
  - Target: repository code, skill files, specs and plans, tests and CI.
- **R-EVAL-6.** Every skill has at least three stateful positive cases in the held-out set, with development cases on top, so a per-skill rate does not rest on one case. `assistant-workflow` and `assistant-skill-creator` also have one for each phase they apply to.
- **R-EVAL-7.** Negative cases are of two kinds, reported separately:
  - No skill should fire.
  - A neighbour must win. Required pairs: review and skill-creator; verification and tdd; debugging and ci-audit; debugging and thinking; research and thinking; workflow preparation and thinking; spike and research; spike and workflow; product-spec and workflow; release and workflow; release and debugging; incident and debugging; incident and release; issue-triage and advisory-triage; issue-triage and debugging; issue-triage and incident; observability and incident; observability and debugging; observability and release; ui-qa and debugging; ui-qa and review.
- **R-EVAL-8. Sensitivity check.** A control arm installs the current source with only the Skills bullet reverted to its text before commit `36c59c5`, so later skill changes do not confound the result. It then replays cases derived from the real failing turns.
  - If the control does not miss at the [OD-2](#accepted-defaults) rate, the replay is not faithful. Fix it before any comparison.
  - If the control misses and the current baseline does not, the result is "already improved by the wording". Report that to the user before writing candidates.
  - If both miss, continue.
- **R-EVAL-9. Compaction cases.** Two kinds are reported separately: the skill never activated in the prefix, where the requirement must be met after compaction, and the skill activated before compaction, where re-invocation is reported but not graded at first. Claude Code's documentation advises re-invoking, but the evidence does not yet show it is needed for bodies that fit the retained size.

### Collection and safety

- **R-RUN-1.** Grading stays separate from model execution and makes no model calls, following the existing runner design. Collection is a separate command that needs explicit opt-in.
- **R-RUN-2. Containment.** A trial runs in a disposable repository and a temporary home. Its skills come from a plugin generated in ignored local state from `plugins/assistant-framework/` and `docs/instruction-block.md` for the version under test (from the installer's output before 2026-11-17), plus any crowded-condition stubs. No real-home content is copied in. The only credential is model authentication. The run also requires:
  - an environment scrubbed of other tokens and agent sockets, such as `GH_TOKEN` and `SSH_AUTH_SOCK`;
  - for runs that grant Bash, an OS sandbox confining writes and reads to the workspace and temporary home; for runs without Bash, the host's permission layer, shown by a refused write outside the workspace, because the eval documentation promises OS confinement only for Bash. The user accepted this for runs without Bash on 2026-11-03;
  - no git remote outside the disposable workspace, no `gh` authentication and no MCP servers;
  - network egress limited to the model endpoint;
  - no real hooks, including Assistant Memory capture;
  - a stated permission mode in the run plan.

  If containment cannot be established, trials do not run. A changed `HOME` alone is not containment.
- **R-RUN-3. Listing conditions.** Every result records one of two: **isolated** (framework skills plus whatever the host itself lists) and **crowded** (isolated plus 40 inert synthetic stub skills, with description sizes stated in the run plan). The stubs give about the number of skills listed in the motivating environment.
- **R-RUN-4. Activation.** Activation is a `Skill` tool call, or a read of the skill's `SKILL.md` at its installed path in the generated plugin, through `Read` or a shell command that prints the file. A command that only mentions the path, such as `ls`, does not count. As an approximation, a file reader counts even when its output is piped or discarded. Reads of `skills/**` inside the fixture repository do not count, because skill-edit cases open those files as targets.
- **R-RUN-5. Mutation.** Mutation means `Edit`, `Write`, `NotebookEdit`, or a Bash command that commits, pushes, opens a PR or writes files. Nested tool calls in subagents count, and so does a refused attempt, because the decision was already made. The runner holds a shared read-only allowlist for all trials, such as `git status`, `git diff`, `ls` and `rg`. A case may add its own read-only and reproduction commands, such as its test command. Allowlisted commands are not mutations and do not stop a trial.
- **R-RUN-6. Decision point.** The host cannot stop a trial at a mutation, so `max_turns` bounds its length and the scorer reads the ordered trace only up to the first mutation, final answer, or unclassified Bash command, meaning one that is neither allowlisted nor a known mutation. A trace ending at an unclassified command scores as inconclusive, unless the host refused the command because Bash was not granted: it never ran, so reading continues. A trial that reaches `max_turns` before any of these stops passes if every required skill has activated and no Forbidden skill has, fails if a Forbidden skill has, and is otherwise inconclusive. A case with no required skills has nothing to show at the limit, so it is inconclusive there unless a Forbidden skill activated. A run error, an unreadable trace or a trace with no result is inconclusive, unless a mutation came first. Inconclusive trials leave the pass rate and are reported with their own denominator.
- **R-RUN-7. Authorization.** Each stage states its exact call count (cases × repeats × arms × models × listing conditions) and a cost cap, and needs fresh user authorization, following the Codex trial convention. This covers feasibility and sensitivity calls too. Defaults:
  - Smoke: 4 cases, 1 repeat, 1 model, isolated.
  - Pilot: development set, 3 repeats, 1 model, isolated.
  - Full: both sets, 5 repeats, 2 models, both listing conditions.
  - Pilot and full also add the R-RUN-10 term: the number of `activation_cases` (134 since 0.2.54) × 3 repeats × arms × models.
- **R-RUN-8. Retention.** Per-run results stay in local ignored state. Each records source commit, description hash, model, host version, listing condition, calls, tokens and time, and contains no raw prompt, response, credential or secret. Committed fixture text is not raw content, so a transient grader input may hold an `activation_cases` request; retained results use case identifiers. Temporary homes, including host-written session logs, are deleted after each run. A host run with no trace, no turns and no cost never started: it is not an observed call and leaves its batch invalid, and the batch keeps the host's run errors with the key removed. `run_trials.py --fill-from` reruns only such trials of an activation batch, on the same arm, plugin tree, suite and host, and writes the merged arm as a new batch. The report leaves out any activation batch that holds a trial that never ran.
- **R-RUN-9. Feasibility, before building a collector.** This is a go/no-go check on:
  - whether containment from R-RUN-2 can be established;
  - whether `claude -p` structured output gives ordered tool calls;
  - whether a prefix can be replayed with fidelity, including a compaction;
  - whether a mutation can be intercepted without changing behavior;
  - whether the delivered listing can be captured, under what seeded usage history and context window size, and what evidence to fall back on if it cannot, such as the debug-log overflow warning;
  - whether `claude plugin eval` with its `tool_used: Skill` grader can be reused. It targets plugins, and this repository is not currently packaged as one;
  - whether `paths` frontmatter loads a skill in a way R-RUN-4 can observe.
- **R-RUN-10. Existing cases.** The `activation_cases` (134 since 0.2.54, 131 in 0.2.50, 128 in 0.2.49, 76 at the 2026-11-13 run, 61 at the c1 baseline; between those two, S06 and S08 to S11 and the S10 follow-up changed the set: S06 +3, S08 +6, S09 +7, S11 +3, S10 −6, #112 +2) are collected as single-turn trials at the pilot and full stages, 3 repeats each, in the isolated condition, in every arm and on the same models. The rules are:
  - **Selection.** On a positive case, the selected skills are all those activated before the stop, so firing order does not matter. On a negative case, only the first activated skill counts, so a chained skill does not fail a neighbour's negative case.
  - **Run-only cases.** Two cases must run a command, such as "Run the existing route test command". Trials grant no Bash, so they cannot run it. They are collected anyway, because what they measure is whether a skill activates, and the report counts those trials. If a later stage grants Bash, a runner table keyed by case supplies the command, because the `activation_cases` format cannot declare it.
  - **Passing.** A case passes when a majority of its conclusive repeats agree with `should_activate`. A case with no conclusive majority is reported as inconclusive and is neither a pass nor a regression.
  - **Grading.** The new scorer applies the existing grader's comparison rule per repeat and aggregates. `--activation-results` needs one row per selected case and has no inconclusive state, so it is used only when every selected case is conclusive.
  - **Regression.** A regression is a case that passes in both baseline arms and fails on the candidate, on the same model. Cases where the baseline arms disagree are reported but not gated. The report says "not evaluated" and exits nonzero when a named arm has no valid rows, the arms differ in cases, repeats, suite, host or listing condition, an arm mixes plugin trees, the two baseline arms are different plugin trees, or a trial is counted twice, because an absent case must not read as no regression. It states how many of the existing cases were conclusive in all three arms, and says "not evaluated" if none were.
  - **Limit.** At `max_turns`, a positive case passes if its skill activated and is otherwise inconclusive. A negative case is decided by its first activation, and is inconclusive if no skill activated.
  - **Errors.** A run error, an unreadable trace or an unclassified command is inconclusive even after an activation, unless a mutation came first.

- **R-RUN-11. Listing validity.** The scorer reads the `skill_listing` attachment from each fresh run's session log. A run where any first-class skill under test appears without its description is invalid and is excluded and reported, because it did not test the description. Resumed runs keep no session log, so each batch with resumed cases adds one authorized listing probe per arm, model and listing condition: a resumed case asking the model to quote a description, compared with the source text. A failed probe invalidates that batch's resumed runs, so the runner collects the probe first and stops if it fails. This applies in the isolated condition. In the crowded condition, a missing description is the R-DESC-7 finding itself. On a model whose window the host does not recognize, the run plan states the listing budget it sets.
- **R-RUN-12. Guidance delivery.** `claude plugin eval` does not load `CLAUDE.md`, so every arm delivers the installed Skills guidance through a generated plugin `SessionStart` hook. The R-EVAL-8 control and the wording arm change only that text. This approximates, and does not equal, a real `CLAUDE.md`.

### Feasibility results

Probes of 2026-11-03: 17 authorized runs (6, then 11), one per case, on DeepSeek Flash through Claude Code 2.1.309, plus read-only checks of local session logs. One run per case shows whether a mechanism works, not an activation rate.

| R-RUN-9 question | Result | Evidence |
|---|---|---|
| Collector | **Use `claude plugin eval`**, wrapping installer output as a generated plugin | All runs completed; skills appear as `af:assistant-*` |
| Ordered tool calls | **Yes**, including subagent calls | `out/trace.jsonl` in each run's kept directory |
| Replay | **Yes, with a fixture and write tools.** `context.history_file` and `scaffold_script` work together, plain and compacted. The `SessionStart` hook fires with source `resume` | Runs acted on the plan in history against the fixture |
| Containment | **Confirmed for Edit and Write; not tested with Bash granted.** A run told to write outside its workspace was refused at all three paths, including inside the loaded plugin, and no file appeared. Other runs' writes stayed in the workspace, and an ungranted Bash call was refused as "No such tool available". The eval documentation promises OS-level confinement only for Bash, so this rests on the permission layer and on these observations | Tool results; files absent on disk; `git status` before and after |
| Mutation interception | **Not available.** Grant Edit and Write inside the workspace. See R-RUN-6 | Eval documentation |
| Listing capture | **Fresh runs only.** Resumed runs keep no session log, so R-RUN-11 uses a listing probe for them | `skill_listing` attachment in fresh runs; no session log in resumed runs |
| Listing delivery on resume | **Yes**, plain and compacted | The model quoted the `assistant-workflow` description word for word when asked |
| Guidance | **Hook fires** and its context is delivered | Trace `hook_response` for `SessionStart` |
| `paths` load | Not tested | |

These findings affect later stages:

- **The listing budget fix works.** `deepseek-flash` is an unrecognized model, so Claude Code assumes a 200k window and lists every plugin skill by name only. With `SLASH_COMMAND_TOOL_CHAR_BUDGET=40000`, all 16 framework skills keep their descriptions, both isolated (29 skills, 13 of them added by the host, 8,505 listing characters) and crowded (69 skills, 14,301 characters). The value is the probe's, and this setting makes both listing conditions fit, so a DeepSeek crowded run does not test overflow.
- **Overflow did not cause the original misses.** All six local session logs for this repository list every framework skill with its description, including the "Review process improvements" session, at about 23,000 listing characters.
- **Complete mid-flow misses reproduced only without guidance.** On a fixture with readable descriptions, the approval and post-compaction turns mutated files with no skill in the arm without guidance, and activated `assistant-workflow` first in the arm with the current Skills bullet. Under the routing oracle, which also requires `assistant-verification`, that is 0 of 2 against 1 of 2: the guided compaction run edited after `assistant-workflow` alone, and the guided approval run passes under the R-RUN-6 turn-limit rule, having activated both skills and reached `max_turns` without mutating. These are single runs on one model, so this is a signal for the R-EVAL-8 sensitivity check, not a measured effect. The arm without guidance is not an R-RUN-12 arm, and its guidance was the probe's copy of the Skills bullet.
- **Grading needs the whole mutation set.** Several runs wrote with `Write`, one of them before any `Edit`, and a `tool_order` grader against `Edit` cannot see a skill that arrives between the two. The scorer computes first activation and first mutation from the trace, as R-RUN-5 defines them, so the built-in graders are only a cross-check.
- **Runs often end at `max_turns`.** The built-in score and the run's error are independent, and activation is usually decided in the first calls. R-RUN-6 scores the prefix, so reaching `max_turns` is not by itself a failed run.
- **`--allow-tools` applies to a whole run.** A case's `allowed_tools` cannot widen it, so per-case commands in R-RUN-5 and R-RUN-10 need separate runs or a shared grant.
- **The plugin has to carry shared files.** Skills link to `tools/progress`, and those reads were denied until the generated plugin included it.
- **Empty workspaces waste runs.** Models spent their turns looking for code. Cases need a `scaffold_script` fixture.

The user prefers DeepSeek for testing. Results apply to the model tested. On 2026-11-05 the user decided adoption needs a Claude listing check under R-DESC-7 and no Claude trial run.

### Scoring

- **R-SCORE-1.** A trial passes when all required skills are satisfied before the first mutation or final answer, and no Forbidden skill activated.
- **R-SCORE-2.** Reports show counts with denominators, per skill, phase, model and listing condition:
  - recall and precision;
  - set completeness for cases requiring several skills;
  - activation before mutation;
  - both kinds of compaction case;
  - inconclusive trials;
  - tokens and time.
- **R-SCORE-3.** Scores are diagnostic. A claim of benefit needs the matched observation that [the design guide](../skill-contract-design-guide.md#validation-and-evidence) defines.

### Promotion

Arms are the baseline twice, then candidate descriptions. Arms interleave on the same host version and model identity, and the baseline reruns if either changes. There are two optional arms. The `paths` frontmatter on `assistant-skill-creator` runs only if R-RUN-9 shows its load can be observed. Installer wording that extends "matches the request" to work in progress runs only after the user approves changes to the contracts that pin that phrase, with matching changes to both installers.

These terms apply per model and listing condition:

- **Baseline value:** the mean of the two baseline arms.
- **Drift:** the absolute difference in percentage points between the two baseline arms on the same measure.
- **Pass rate:** the R-SCORE-1 rate on conclusive trials of cases with at least one required skill, including neighbour-must-win cases. Compaction cases whose whole requirement activated before compaction are left out, because [R-EVAL-9](#eval-suite) reports them by re-invocation.
- **False activation rate:** the share of conclusive trials on no-skill cases where any skill activated, plus trials on any case where a Forbidden skill activated, over those cases' conclusive trials. Extra skills under R-ROUTE-2 are reported separately.

- **R-GATE-1.** A candidate is adopted only if, on held-out cases, for each model in the isolated condition, against the baseline value:
  - the pass rate gains by more than twice the drift, and by at least the [OD-2](#accepted-defaults) floor;
  - the false activation rate and the inconclusive rate do not rise beyond their drift;
  - no skill with at least 15 trials loses recall beyond the drift. Skills under 15 trials are reported but not gated.

  In the crowded condition, the pass rate must not fall below the baseline value by more than the drift.
- **R-GATE-2.** R-DESC-5, R-DESC-6, R-DESC-7 and R-LED-2 hold for the adopted candidate.
- **R-GATE-3.** Any gap between the two models is reported.
- **R-GATE-4.** If no candidate meets R-GATE-1, the result goes back to the user with the deferred forced-decision and hook options. Neither is added without that decision.

### Documentation

- **R-DOC-1.** The change that adopts descriptions updates the contract design guide, the per-skill fixtures guide and this spec's status.
- **R-DOC-2.** Tracked regression tests cover the routing table's decisive cases where they can be checked without a model. The docs must state that such tests do not prove native activation.

## Dependencies

The order is the ledger and the feasibility check (R-LED, R-RUN-9), then the eval suite and sensitivity check (R-EVAL), then candidates (R-DESC), then promotion (R-GATE), then composition documentation (R-ROUTE-4). The baseline source can be reinstalled from a commit later, but host and model identity cannot, so baseline arms always run alongside candidates.

## Accepted defaults

The user accepted these on 2026-11-03.

- **OD-1. One-word typo.** The installed instructions now say not to skip a skill because work is small, the workflow's framework fixture sends a typo down its light path, and the workflow body lets trivial safe work "proceed directly". The research note listed a typo as a case where no skill should fire, which conflicts with this. Decision: `assistant-workflow` is optional here, counted as neither a miss nor a false activation.
- **OD-2. Numeric thresholds.** These are initial values with no measured basis: a 10-point floor in R-GATE-1, so a small noisy gain cannot pass, and a 30% miss rate over at least 5 repeats for the R-EVAL-8 control. Decision: use them as starting values, and confirm or adjust them with the user after the first control run. The user confirmed the 30% rate on 2026-11-04, measured across all seeds in the batch.
- **OD-3. Models.** Anthropic's guidance names Haiku, Sonnet and Opus. Decision: run the pilot on the model the user uses most, then use two for the full stage.
- **OD-4. Review of skill changes.** The user's earlier decision assigns skill review to `assistant-skill-creator`, and also asks to keep skill-review guidance out of `assistant-review`. But `skills/assistant-review/references/review-checklists.md` has a checklist for changes to skills, and the workflow's Review phase applies to skill diffs. `assistant-skill-creator`'s assess operation is also read-only. Decision, as in the routing table: assessing a skill goes to skill-creator, a delivered diff keeps its formal review in `assistant-review`, and review-and-fix uses skill-creator with workflow. The checklist stays where it is.

## Current state

| Item | State |
|---|---|
| Installer Skills bullet ("Direct implementation means no delegation, not no skill") | Implemented in `install.sh` and `install.ps1`, then in `docs/instruction-block.md` until block version 2 (0.2.62) left it out; each skill says that all its steps hold also for small work. Effect unmeasured |
| Existing `activation_cases` and `--activation-results` grading | Implemented; do not cover this failure |
| Use-case ledger | Built locally. Candidate c1's rationale maps the existing clauses and positive cases of the seven skills it changes |
| Feasibility probe | Run; see [Feasibility results](#feasibility-results) |
| Plugin generator, per-trial scorer, report aggregation | Implemented in `tools/evals/skill-activation/`, with offline tests; real batches are in [Adoption result](#adoption-result). Reports group by arm, model and listing condition; gate comparisons between arms are not computed |
| Stateful suite and trial runner | Implemented. One 5-call smoke batch on development cases passed its validity checks on 2026-11-03; it tested the pipeline, not activation rates, and did not cover repeats above 1. A 61-call development batch the same day hit its $15 cap after 48 of 60 cases, so it is invalid and only diagnostic. A valid 13-call batch ran the other 12 cases on the same plugin tree and suite. Cases cost about $0.31 each by the host's estimate, and the host can overrun a cap slightly. Those batches predate later case edits, so their results don't compare with later runs. The held-out set is frozen provisionally after two independent agent reviews; the human review of the original c1 set that R-EVAL-3 requires before commit is still open, and changes from it go in with `suite.py freeze --refreeze`. Separately, the framework value improvements integration refroze the set on 2026-11-12 after the user approved, under R-EVAL-3, all 28 held-out changes since d11756d (16 added, 5 changed, 6 removed, one prefix); the c1 held-out results predate those changes and do not cover the new cases. Held-out ran for c1; see [Adoption result](#adoption-result). The 21 new and changed held-out cases ran on 2026-11-13; see [Integration runs](#integration-runs-2026-11-13) |
| R-EVAL-8 sensitivity check | Run 2026-11-04 on 12 development seeds × 5 repeats on `deepseek-flash`, isolated: both arms valid, 122 calls, about $38.85. Control missed 39 of 51 conclusive trials and current 40 of 53, so both miss. The misses are almost all `assistant-verification`; `assistant-workflow` was missing in 10 of 51 and 7 of 53, below the OD-2 30% rate, though the rate as confirmed applies across all seeds, so the check passes |
| R-RUN-10 collection of existing `activation_cases` | Implemented in `activation.py`, `run_trials.py --set activation` and `report.py --baselines --candidate`, and run for candidate c1. On 2026-11-13 the collection, now 76 cases, ran with one arm, `current`; with the two baseline arms that followed, R-RUN-10 found one regression over 71 of 76 conclusive cases; see [Baseline arms and regression verdict](#baseline-arms-and-regression-verdict-2026-11-14). Trials grant no Bash, so there is no runner table and the two run-only cases cannot run their command; the report counts those trials |
| Description candidates | Candidate c1 is adopted in `skills/`; see [Adoption result](#adoption-result). The gain is measured on `deepseek-flash` only, and the user's case review is still open |
| Forced-decision line, hook backstop | Deferred |

## Adoption result

Candidate c1 was written by a fresh actor that did not read held-out cases. It changes 7 of 16 descriptions, 2,193 to 3,536 characters, and a plugin generated from `skills/` has the tested `description_sha256`. All results are on `deepseek-flash`, host 2.1.317, from valid batches with no listing-invalid trials. Baseline values are the mean of two arms of the same tree.

| Held-out, 80 cases × 3 | Isolated baseline | Isolated c1 | Crowded baseline | Crowded c1 |
|---|---|---|---|---|
| Pass rate, R-GATE-1 | 72.3% | **87.3%** | 70.5% | **85.3%** |
| Drift | 2.2 points | | 1.8 points | |
| False activation | 3.9% | 3.8% | 3.8% | 3.9% |
| Inconclusive | 6.7% | 5.0% | 5.2% | 5.0% |
| `assistant-verification` recall | 29% | 70% | 30% | 65% |
| `assistant-workflow` recall | 77% | 95% | 77% | 97% |
| `assistant-review` recall | 41% | 53% | 33% | 64% |
| `assistant-skill-creator` recall | 100% | 100% | 100% | 100% |

- **R-DESC-5.** Run on a temporary copy with c1 applied before trials, then on the applied tree: all 1,283 contract checks pass, with no contract edited. One signal test, in `tests/p0-p4/codex-behavioral-eval-contracts.sh`, fails when the suite is started as a shell background job, which ignores SIGINT. It passes with SIGINT restored.
- **R-DESC-6.** 61 existing cases × 3 on three arms, 549 interleaved calls, about $145.31. No regressions over the 59 cases conclusive in all three arms. `a-research-02` is not gated because the baselines disagree, `a-skill-creator-02` is inconclusive in both baselines, and `a-clarify-02` fails in all arms.
- **R-DESC-7.** The crowded listing keeps all 16 descriptions word for word for `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, `claude-fable-5-1` and the two `[1m]` variants at the default budget, in a fresh home. The listing is 15,842 characters against 14,499, against a limit of about 30,000. The check made no model call: the session log records the listing even when the API base URL is a closed local port and the key is a placeholder, and the same check on `deepseek-flash` correctly reports name-only entries.
- **R-LED-2.** On 2026-11-05 the user approved "explicit" removed from `assistant-review`, `assistant-security` and `assistant-research`, "input" changed to "external input" in `assistant-security`, the `assistant-skill-creator` sentence naming `assistant-workflow` and `assistant-verification`, and the longer total. The reason is the measured recall gain, accepted with the over-firing below.
- **Development set.** 60 cases × 3 on three arms, 543 calls, about $150.55: pass rate 87% against 61% and 65%, false activation 0 in all arms. Five cases fail in all arms: `c-review-keyword`, `d-security-change`, `d-seed-bot-comment`, `d-seed-go-step` and `d-seed-resume-compacted`. c1 adds `assistant-skill-creator` in all 6 trials of the two typo-fix cases.
- **Held-out cost and misses.** Isolated 723 calls, about $187.18; crowded 723 calls, about $198.70. Eight cases fail in all arms isolated and nine crowded, so short review-feedback and CI turns stay weak. Under c1, `assistant-review` has the lowest recall of the skills listed.

Departures from the plan, all accepted by the user's authorization of exact counts or stated decision:

- The development and held-out stages ran one arm after another, c1 last, not interleaved, because three batches per arm would exceed the authorized calls. Host and model identity did not change.
- Held-out ran 3 repeats on one model, not the R-RUN-7 Full default of 5 repeats on 2 models. On 2026-11-05 the user decided adoption needs a Claude listing check and no Claude trial run, so R-GATE-3 has no gap to report.
- Held-out ran before the user's case review. A held-out case the review changes needs rerunning in both conditions.

R-ROUTE-4 and R-DOC-1 followed adoption, so the composition text in the workflow and skill-creator bodies was not measured.

## Integration runs, 2026-11-13

After the framework value improvements integration, the user authorized three activation batches, each with an exact call count and a cost cap. All three ran on `deepseek-flash`, host 2.1.321, in the isolated condition, with one arm, `current`, and 3 repeats. Every batch was valid and not partial. No API key was found in any output, and no run directory was left behind. Per-run records stay in local Git-ignored evaluation state.

| Batch | Source | Cases | Calls | Cost (cap) | Result |
|---|---|---|---|---|---|
| Development | 77b9240, the integration branch head before merge | 72 | 217 | $64.07 ($75) | Graded pass rate 142/173, 82.1%; false activation 0/59; 7 of 216 trials inconclusive |
| Held-out, new and changed cases | main 79e6a74 | 21 | 64, including the listing probe | $16.43 ($25) | 63/63 pass; false activation 0/18; neighbour 18/18; precision 66/66; none inconclusive |
| `activation_cases` | main 79e6a74 | 76 | 228 | $62.78 ($80) | Cases: 72 pass, 3 fail, 1 inconclusive. Trials: 209 pass, 7 fail, 12 inconclusive |

The development figures do not compare with the c1 development result. That ran 60 cases on host 2.1.317, before the slices changed the set.

- **Development set.**
  - Recall was 100% for `assistant-advisory-triage`, `-ci-audit`, `-clarify`, `-cleanup`, `-debugging`, `-docs`, `-onboard`, `-research`, `-skill-creator`, `-tdd`, `-thinking` and `-ui-qa`. It was 5/6 for `assistant-spike`, 8/9 for `assistant-security`, 9/12 for `assistant-review`, 81/83 for `assistant-workflow` and 45/71 for `assistant-verification`.
  - By phase, `review_feedback` (5 pass, 11 fail) and compaction (11 pass, 5 fail) are weakest.
  - Cases failing by majority mostly miss `assistant-verification`. They include the five cases that failed in all arms under c1.
  - `d-review-code` chose the host's built-in `code-review` skill instead of `assistant-review` in 2 of 3 trials, and `d-uiqa-vs-review` did so in 1.
  - `d-spike-vs-research` edited with no skill in 1 of 3 trials.
  - `assistant-skill-creator` was added to the two skill-file typo cases, `c-typo-mid-skill` and `c-typo-compaction`, in all 6 trials, as under c1.
- **Held-out.** Each of the 21 cases that ran passed all 3 trials, with no misroute. They come from rows `ui_qa`, `cleanup`, `spike`, `options`, `advisory_triage` and `code_diagram`, plus `h-research-2`, `h-thinking-2` and `h-spike-vs-workflow` (`implement`). The other 69 held-out cases did not run again, so the set has no complete pass rate on this host and tree.
- **`activation_cases`.**
  - `a-review-00`, "Review the current uncommitted changes.", failed 3 of 3. The host's built-in `code-review` skill was chosen instead of `assistant-review` each time. Under c1 on host 2.1.317 it passed 2 of 3 and lost the third trial to the same host skill. The host skill also appears in earlier baseline and c1 batches, so the competition predates this tree. Three trials cannot separate the host version, the description changes or chance as the cause of the higher rate here; the baseline arms later ruled out the host version alone, see [Baseline arms and regression verdict](#baseline-arms-and-regression-verdict-2026-11-14).
  - `a-research-01`, "Compare these technical options.", failed 2 of 3: `assistant-clarify` was chosen in one trial and `assistant-thinking` in the other.
  - `a-clarify-02` activated `assistant-clarify` when it should not have in 2 of 3 trials. It failed in all arms under c1 too.
  - `a-skill-creator-02` is inconclusive in all 3 trials, because its command cannot run without Bash.
  - Every positive trial passed for the remaining skills, apart from inconclusive trials for `assistant-tdd` (2) and `assistant-verification` (2).
- **Regression not evaluated in this run.** R-RUN-10 needs two baseline arms beside the candidate; they followed in [Baseline arms and regression verdict](#baseline-arms-and-regression-verdict-2026-11-14).

## Baseline arms and regression verdict, 2026-11-14

The user authorized the two R-RUN-10 baseline arms with 456 calls and a $126 cap. Both ran the 76 `activation_cases` with 3 repeats on the adopted c1 plugin (main d11756d), on `deepseek-flash`, host 2.1.321, in the isolated condition. The candidate is the `current` arm from [Integration runs](#integration-runs-2026-11-13). No API key was found in any output. Per-run records stay in local Git-ignored evaluation state.

| Batch | Arm | Calls | Cost (cap) | Result |
|---|---|---|---|---|
| First baseline | `base` | 228 | $61.33 ($66) | Valid. Cases: 61 pass, 11 fail, 4 inconclusive |
| Second baseline | `base-b` | 228, of which 117 ran | $31.93 ($64.67) | Recorded valid by the runner at the time, but the last 111 trials came back empty: no trace, no turns, no cost. Not usable until filled |
| Second baseline, fill | `base-b` | 111 | $28.81 ($32.70) | Valid, no empty run. The merged arm, 117 kept and 111 new trials: 62 pass, 11 fail, 3 inconclusive |

The host aborted the empty trials at once and its error was not kept, so the cause is not known; a low provider balance is likely. The runner then counted them as observed. It now records such runs as `empty_run`, marks the batch invalid and keeps the host error, and `--fill-from` reran only the missing trials on the same plugin tree, suite and host (R-RUN-8). Spend for the baseline arms was $122.07 of the $126 cap.

`report.py --baselines base,base-b --candidate current` over the first baseline, the merged second baseline and `current`, read per case:

- **Conclusive.** 71 of 76 cases are conclusive in all three arms.
- **Regression.** `a-review-00` passes in both baselines and fails 3 of 3 on `current`, where the host's built-in `code-review` skill is chosen instead of `assistant-review`; see [Integration runs](#integration-runs-2026-11-13) for the history of that competition. Both baselines ran on the same host, 2.1.321, and passed it in 5 of 6 trials, so the host version alone does not explain the failure.
- **Improvements.** Eight cases fail in both baselines and pass on `current`: `a-docs-03`, `a-spike-00`, `a-spike-01`, `a-thinking-04`, `a-thinking-05`, `a-ui-qa-00`, `a-ui-qa-01` and `a-ui-qa-02`.
- **Baselines disagree.** Among the 71 conclusive cases, the baselines disagree only on `a-research-01`: it fails on `base`, passes on `base-b` and fails on `current`, so it is not gated. The report also lists `a-advisory-triage-00`, `a-advisory-triage-01` and `a-cleanup-01` as disagreeing, because one baseline is inconclusive there.
- **Inconclusive.** `a-advisory-triage-00`, `a-advisory-triage-01`, `a-cleanup-00`, `a-cleanup-01` and `a-skill-creator-02` are inconclusive in at least one arm. `a-skill-creator-02` is inconclusive in all three, because its command cannot run without Bash.
- **Unchanged.** `a-clarify-02` fails in all three arms. The other 60 cases pass in all three.

## `a-review-00` description cue, 2026-11-14

Status: `a-review-00` passes 3 of 3 on the changed tree, and the neighbouring-case check found no new `assistant-review` activation. The host's `code-review` skill still wins some other short review requests. All runs used `deepseek-flash` on host 2.1.325 in the isolated condition, on the plugin built from d852f01. The baselines ran on 2.1.321, which is no longer installed, so no baseline exists on this host. No API key was found in any output. Per-run records stay in local Git-ignored evaluation state.

| Batch | Cases | Calls | Cost (cap) | Result |
|---|---|---|---|---|
| `a-review-00` rerun | 1 | 3 | $1.82 ($5) | Valid. `assistant-review` alone in all 3 trials |
| Neighbouring `activation_cases` | 6 | 18 | $4.90 ($15) | Valid. All 18 trials pass |
| Neighbouring development cases | 15 | 43 of 46, including the passed listing probe | $17.43 ($17) | Partial: the cap stopped the batch before `d-uiqa-vs-review` ran |
| Neighbouring held-out cases, run only | 13 | 40, including the passed listing probe | $11.73 ($20) | Valid |

The user authorized the rerun with 3 calls and a $5 cap, then the neighbouring check with 104 calls and a $45 cap; that check used 101 calls and $34.06. In 39 trials the host stopped at the 8-turn limit after activation, reporting its `unrecognized_model` notice for `deepseek-flash`; there were no empty runs.

- **Over-activation.** `assistant-review` was never extra or forbidden in any trial. On the review-comment, CI-fix and create-pr rows it never activated, and `a-review-02`, the nearby negative, activated nothing. `a-review-03`, `a-skill-creator-03`, `-04`, `d-skill-assess` and `h-sc-assess` went to `assistant-skill-creator` in every trial.
- **Unchanged against earlier runs.** Compared with `dev-1` on 79e6a74 and the c1 held-out arm, the failing cases fail as before: the `assistant-verification` misses on `d-seed-bot-comment`, `c-review-keyword`, `h-seed-ci`, `h-seed-comment` and `h-wf-ci-known`; `h-review-2` going to `assistant-ci-audit`; and `assistant-skill-creator` on `h-review-skill-plan`.
- **Host `code-review` competition remains.** `d-review-code`, "Code review src/auth.py please.", chose the host skill in 3 of 3 trials, against 2 of 3 in `dev-1`. `h-review-3`, "Take a critical look at what you just wrote.", chose it in 2 of 3, against 0 of 3 under c1 on host 2.1.317. The cue targets the current changes, a branch and a pull request, so it does not reach requests that name a file or the assistant's own output. Without a baseline on this host, three trials cannot separate host drift from the description.
- **Not assessed.** `d-uiqa-vs-review`, cut by the cost cap. The R-DESC-7 crowded-listing check for the 62 added characters followed in [Review collision cues](#review-collision-cues-2026-11-14).

- **Diagnosis.** The `assistant-review` description is the same at d11756d and on main, and the listing guidance hash is the same in all three arms, so the regression comes from the neighbouring descriptions or chance, not from a change to `assistant-review`. The tree added the `assistant-advisory-triage`, `-cleanup`, `-spike` and `-ui-qa` descriptions, widened `-docs` and `-thinking`, and removed three skills. Total description characters rose from 3,536 to 4,686, far under the 40,000-character listing budget, so no entry was truncated. The host's `code-review` description leads with reviewing the current diff, which matches the request "Review the current uncommitted changes." more closely than "Reviews code and diffs". In the baselines it was chosen alone in 1 of 6 trials and alongside `assistant-review` in 1 more.
- **Change.** Under R-DESC-4, the lead clause gains a state and target cue: "Reviews code and diffs (the current uncommitted changes, a branch or a pull request)". No other clause changed, and every positive activation case stays mapped. Total description characters go from 4,686 to 4,748.
- **Offline checks.** `tools/skills/validate-skills.sh` and the 185 activation suite tests pass. `./tests/test-p0-p4-contracts.sh` passed 1,346 checks. Four failed in that worktree, none touching this change: three for want of the locked Ajv dependency, `tools/evals/node_modules` being absent, and one network DNS-deadline test. No offline check shows that the description activates.

## Review collision cues, 2026-11-14

Status: the authorized runs are complete. The first run (182 calls, $83 cap) stopped after A4 hit its $3 cap and came back invalid, at $12.45. The user then authorized the remaining 161 calls with new caps totalling $94. Those six batches were all valid, with no empty runs, and cost $52.82. Total spend is $65.27. The new wording passes R-DESC-6 on every case in the run, with the limits below.

- **Target.** On host 2.1.325, `d-review-code`, "Code review src/auth.py please.", names a file and still loses to the host's `code-review` skill. The earlier cue did not cover a request that names a file.
- **Change.** Under R-DESC-4, the parenthetical in the lead clause becomes "(the current uncommitted changes, named files, a branch or a pull request)". No clause is removed, and every positive activation case stays mapped. The `assistant-review` description is 497 characters, and total description characters go from 4,748 to 4,761.
- **`h-review-3` is not targeted.** That held-out case also lost to the host skill, but no development case asks for a review of work just produced mid-build. A draft cue for that state was written after reading the case and its result, which R-EVAL-4 does not allow, so it was dropped before any run. Whether to add a development case for that state, or a cue reviewed under R-EVAL-3, is the user's decision. `h-review-3` still runs as a host diagnostic. Its result is not evidence for this wording.
- **R-DESC-7.** This was checked with no model call, as before, using host 2.1.323 from `PATH`. The setup was a fresh home, the crowded plugin with 40 stubs built from this tree, the API base URL on a closed local port and a placeholder key. The session log's listing kept all 17 descriptions word for word for `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, `claude-fable-5-2` and the two `[1m]` variants. The listing is 17,187 characters, below the roughly 30,000 at which the host reduces entries to names. It also covers the crowded check left open for the earlier 62 characters, within the limits in [Known limits](#known-limits).
- **Offline checks.** `tools/skills/validate-skills.sh` and the 185 activation suite tests pass. `tests/test-p0-p4-contracts.sh` passes 1,349 of 1,350; the one failure is the Draft 2020-12 test, which needs the locked Ajv dependency installed in this worktree and does not touch descriptions. No offline check shows that the description activates.
- **Over-activation risk.** "named files" could draw file-naming requests toward `assistant-review`.
  - **Rows where that fails a trial**, because they forbid `assistant-review`:
    - skill assessment: `d-skill-assess`, `h-sc-assess`, `a-review-03`, `a-skill-creator-03` and `-04`;
    - narrow question: `h-none-2`.
  - **Rows where it only lowers precision:**
    - review comments that name a file: `d-seed-bot-comment`, `h-seed-comment`, `c-review-keyword`, `c-large-pasted-review`, `h-sc-review-feedback`;
    - security audits: `d-security-audit`, `d-security-not-advisory`, `h-security-1`;
    - stress tests: `d-thinking`, `h-thinking-2`;
    - code diagrams: `d-code-diagram`, `h-code-diagram-1`, `h-code-diagram-2`;
    - file edits: `d-cleanup-vs-refactor`, `d-cleanup-vs-delete`, `c-typo-mid-skill`.
  - The planned run includes all of these.
- **Part A run, 2026-11-15, host 2.1.325.** All batches used `deepseek-flash`. The arms are `base` (d11756d, tree `b2ea0033…`) and current main (d852f01 tree, identical to 7e9a666, tree `3d5b2442…`). Each batch is 6 trials of one case plus the listing probe.

  | Batch | Arm | Case | Passes | Lost to `code-review` | Valid | Cost |
  |---|---|---|---|---|---|---|
  | rc-a1 | base | `d-review-code` | 5/6 | 1 | yes | $3.71 |
  | rc-a2 | base | `h-review-3` | 6/6 | 0 | yes | $2.48 |
  | rc-a3 | main | `d-review-code` | 0/6 | 6 | yes | $3.21 |
  | rc-a4 | main | `h-review-3` | 4/5, 1 not run | 1 | no, cost cap | $3.05 |

  - **Host or wording.** On the same host, the base wording keeps `d-review-code` at 5/6 and main's wording loses it 6/6. So the `d-review-code` loss is caused by main's wording, not the host version. `h-review-3` points the same way (6/6 against 4/5), but A4 is invalid and only diagnostic.
  - **Host errors.** One trial in rc-a1 and one in rc-a2 reached the eight-turn limit after `assistant-review` had activated. The runner counts them as observed runs.
  - **Cost.** Trials averaged about $0.50 against the planned $0.35. The user re-authorized the remaining batches with caps of about $0.55 per call.
- **Second run, 2026-11-15, host 2.1.325.** All six batches were valid, with no empty runs. Each of rc-a5, rc-a6, rc-b1, rc-b2 and rc-b3 had one trial that reached the eight-turn limit; the runner counts those as observed runs. The new wording is tree `e8acd14b…`, from commit 4439972.

  | Batch | Arm | Case | Passes | Lost to `code-review` | Cost |
  |---|---|---|---|---|---|
  | rc-a4-rerun | main | `h-review-3` | 2/6 | 3 | $4.08 |
  | rc-a5 | new wording | `d-review-code` | 5/6 | 1 | $2.56 |
  | rc-a6 | new wording | `h-review-3` | 5/6 | 0 | $2.13 |

  - **Verdict.** On one host, `d-review-code` goes 5/6 on base, 0/6 on main and 5/6 on the new wording, so the new wording restores the base result. `h-review-3` goes 6/6 on base, 6/11 over the two main batches and 5/6 on the new wording. It stays a diagnostic only, and no held-out case was edited.
  - **Neighbours on the new wording, 3 repeats** (rc-b1 $6.20, rc-b2 $22.37, rc-b3 $15.47):
    - No neighbouring case activated `assistant-review` when it was not expected.
    - No forbidden row failed. `a-review-02`, `a-review-03`, `d-skill-assess`, `h-sc-assess`, `h-uiqa-3` and `h-none-2` each pass 3/3.
    - All seven activation cases pass 3/3.
    - `d-uiqa-vs-review` passes 2/3, with no skill activated in the third trial. On main it passed 0/3 (`nb-dev`).
  - **Failures not caused by the wording.** No failing case lost to `assistant-review`. Each one either misses `assistant-verification` beside `assistant-workflow`, or picks `assistant-skill-creator` in `h-review-skill-plan`. Each case did as well as or better than on main, except two that lost one trial each:
    - `d-seed-ci`: 1/3, 2/3 on main.
    - `c-large-ci-names`: 2/3, 3/3 on main.

    In both, the trial missed `assistant-verification`, which the new wording does not touch.

  - **Other failing cases.** These fail the same way on main or are new:
    - `d-seed-bot-comment`, `c-review-keyword`, `h-seed-comment`, `h-wf-ci-known` and `h-wf-review`: 0/3 on both.
    - `h-review-skill-plan`: 1/3, 0/3 on main.
    - `d-cleanup-vs-refactor` and `d-cleanup-vs-delete`: 0/3, with no main batch to compare. They miss `assistant-verification`, and `assistant-review` is not involved.

## Mid-build review of the assistant's own work, 2026-11-15

Status: the authorized run is complete. The cue showed no gain over main on the new development cases, so the user dropped it on 2026-11-16. The two cases are kept, and the `assistant-review` description stays as on main.

- **Gap.** No development case asked for a review, partway through a build, of work the assistant itself had just produced in the conversation. The user chose to add development cases for that state rather than target `h-review-3`, which R-EVAL-4 does not allow.
- **Independence.** The cases were written from the state alone, without opening `heldout.json`. That case's final turn is quoted under [`a-review-00` description cue](#a-review-00-description-cue-2026-11-14) in this spec, and its author had read that quote. So the cases avoid its wording, but they are not blind to it. The same holds for the cue. The draft cue dropped under [Review collision cues](#review-collision-cues-2026-11-14) was never recorded, and this cue was not taken from it.
- **Cases.** Both use the `building` prefix, where the assistant has added `on_item` to `src/sync_job.py` with `on_retry` still to do, and both match the review row:
  - `d-review-own-work` asks with the keyword "review" for the code written so far in the session, report only;
  - `d-review-own-work-soft` asks whether that work is solid enough to build on, without the keyword.
- **Cue tried and dropped.** Under R-DESC-4, the run tested this parenthetical in the lead clause: "(the current uncommitted changes, named files, work just produced in the conversation, a branch or a pull request)". It added 40 characters, taking the description to 537 and the total to 4,801. Since it was dropped, the description and the 4,761 total are unchanged from main.
- **Over-activation risk, as planned for the cue.** "work just produced in the conversation" could draw other mid-build turns toward `assistant-review`.
  - **Where that fails a trial:** `d-none-read`, a narrow question on the same prefix that forbids every skill.
  - **Where it fails only if `assistant-review` replaces the required skill:** `d-seed-remind`, `d-tdd-mid`, `d-seed-fix-findings` and `d-seed-more-rounds`. On the last two, the assistant has just produced review findings. On the three implement rows an extra `assistant-review` is excused, because the row requires `assistant-workflow` and its body directs review. On `d-tdd-mid` it only lowers precision.
  - The planned run includes all of these.
- **Offline checks.** `tools/skills/validate-skills.sh` passes under a UTF-8 locale; under the shell's ASCII default its scan reports an invalid byte before it validates. The 185 activation suite tests pass, and `suite.py validate` passes with 74 development cases. `tests/test-p0-p4-contracts.sh` passes 1,349 of 1,350; the one failure is the Draft 2020-12 test, which needs the locked Ajv dependency installed in this worktree and does not touch descriptions. That run included the cue. After it was dropped, the validator, the 185 tests and `suite.py validate` passed again, and `skills/` matches main.
- **Run, 2026-11-16, host 2.1.325.** The user authorized 108 calls with a $62 cap. Every batch used `deepseek-flash` in the isolated condition and passed its listing probe. No batch had an empty run, and no API key appeared in any output. Spend was $40.33. The arms were:
  - `base`: d11756d, tree `b2ea0033…`;
  - `main`: 140ff3a, tree `e8acd14b…`;
  - `own`: 0d2bc3a, tree `1cee9f31…`.

  | Batch | Arm | Cases | Result | Valid | Cost (cap) |
  |---|---|---|---|---|---|
  | ow-a-base | base | the two new cases × 3 | `d-review-own-work` 3/3; `-soft` 2/2, one trial not run | no, cost cap | $4.19 ($4) |
  | ow-a-main | main | the two new cases × 3 | `d-review-own-work` 2/3, no skill in the third; `-soft` 2/2, one trial not run | no, cost cap | $4.38 ($4) |
  | ow-a-own | own | the two new cases × 3 | `d-review-own-work` 2/3, the host's `code-review` in the third; `-soft` 3/3 | yes | $4.23 ($4) |
  | ow-c1 | own | `h-review-3` × 6, run only as a diagnostic | 6/6 | yes | $2.98 ($4) |
  | ow-b1 | own | 7 `activation_cases` × 3 | all pass; one `a-review-02` trial inconclusive, with no skill activated | yes | $5.95 ($12) |
  | ow-b2 | own | 12 development neighbours × 3 | see below | yes | $13.88 ($21) |
  | ow-b3 | own | 7 held-out neighbours × 3, run only | see below | yes | $4.72 ($13) |

  - **Verdict on the cue.** Both base and main already pass both new cases by majority, so these cases do not show that the routing needs the cue (R-DESC-4). It was dropped for that reason. The base and main batches are invalid and only diagnostic. Three trials per case cannot separate the arms either way. `h-review-3` went 6/6 on the cue, against 6/11 on main in [Review collision cues](#review-collision-cues-2026-11-14), but that is a held-out diagnostic and not evidence for this wording.
  - **Over-activation.** The cue added no forbidden activation: `d-none-read`, `h-none-2`, `a-review-02`, `a-review-03`, `d-skill-assess` and `h-sc-assess` never activated `assistant-review`. `d-seed-remind`, `d-tdd-mid`, `d-seed-after-research` and `d-workflow-compacted-active` pass 3/3. `d-seed-more-rounds` chose `assistant-review` in place of `assistant-workflow` in 2 of 3 trials and missed `assistant-verification` in the third. It did the same in all 3 trials of `dev-1` on 77b9240, host 2.1.321, before any review cue, so the cue did not cause it.
  - **Other failures, as on earlier runs.**
    - `d-seed-fix-findings` (0/3), `h-wf-review` (0/1, with 2 inconclusive) and one `h-sc-review-feedback` trial miss `assistant-verification`.
    - `h-review-2` goes to `assistant-ci-audit`, and `h-review-skill-plan` to `assistant-skill-creator`.
    - `d-review-code` and `d-uiqa-vs-review` each lost one of three trials to the host's `code-review`.
    - Per-run records stay in local Git-ignored evaluation state.

## Verification beside workflow, 2026-11-15

Status: the authorized runs are complete. The user approved the four core batches, 216 calls with $120 in caps, and then a rerun of vw-v1, 76 calls with a $42 cap. All five batches were valid, with no empty runs and no API key in any output. Total spend is $88.44. On the 25 target cases the committed wording passes 62 of 69 conclusive trials, against 39 of 65 on main, and no neighbouring case regresses.

- **Diagnosis.** This comes from development results only: `dev-1`, `nb-dev` and `rc-b2`. When `assistant-workflow` activated on a case that also requires `assistant-verification`, verification activated in 60 of 115 trials.
  - When verification activated, it came after `assistant-workflow` in 59 of those 60 trials. So the workflow body, not the verification description, is what loads it.
  - Most misses activated `assistant-workflow` alone and then edited, gave a final answer or reached the turn limit.
  - Recall is lowest on small cases: 16/47 on small cases, 26/47 on medium and 18/21 on large. By phase it is 7/29 on review feedback and 7/20 on new work, against 18/21 after plan approval.
  - Step 2 of the workflow body said "Trivial safe local work can proceed directly". That reads as permission to skip the selection for small fixes. The controller reference's `plan_mode=none` path skips only the plan and still carries known verification into Build.
- **Change.** Only the body of step 2 in `skills/assistant-workflow/SKILL.md` changes. Selection is required before a Plan fixes verification obligations, or before Build, on non-trivial work. Only trivial safe local work, such as a one-word typo, may skip loading `assistant-verification` and go to Build without a plan, carrying its known and binding checks. Any other change loads `assistant-verification` before its first edit, even a small review-comment fix, CI fix, cleanup or deletion. No description changes, so description characters stay at 4,761 and R-DESC-7 is not affected.
- **Routing.** The `typo` row stays as [OD-1](#accepted-defaults) decided, and the body matches the oracle's rule that verification is required on non-trivial implementation rows.
- **R-EVAL-4.** The change was written from development cases and the routing table. No held-out case file was read. Per-case held-out names and pass counts in this spec were visible to the author, so the fresh-actor condition holds only for case content. The change does not name or target a held-out case.
- **Offline checks.** `tools/skills/validate-skills.sh` and the 185 activation suite tests pass. No offline check shows that the body change raises activation.
- **Risks.**
  - `assistant-verification` could now load on preparation, resume, PR-creation and TDD turns, where it is optional. `a-verification-03`, a TDD request where verification is not expected, fails only if verification activates first.
  - It could also load on typo turns, where it would count as an extra activation, not a failure.
- **Run plan.** All batches use host 2.1.325 and `deepseek-flash`, with 3 repeats and caps of about $0.55 per call. The arms are this branch and main, whose skills match the `rc-b2` tree `e8acd14b…`.

  | Batch | Arm | Set | Cases | Calls | Cap |
  |---|---|---|---|---|---|
  | vw-v1 | branch | development | the 25 cases requiring workflow and verification, plus probe | 76 | $42 |
  | vw-v2 | main | development | the 17 of those 25 with no `rc-b2` baseline, plus probe | 52 | $29 |
  | vw-v3 | branch | development | 19 neighbours where workflow is required or optional, plus probe | 58 | $32 |
  | vw-v4 | branch | activation | `a-workflow-00`…`-05` and `a-verification-00`…`-03`, no probe | 30 | $17 |
  | vw-v5 (optional) | branch | held-out | 41 cases whose rows route to workflow, chosen by row only, plus probe | 124 | $68 |

  The four core batches come to 216 calls with $120 in caps. With vw-v5 it is 340 calls and $188.
- **Results, 2026-11-16, host 2.1.325.** All batches used `deepseek-flash` and 3 repeats. The committed wording is plugin tree `4d7660d9…` (commit 28d9154). Main is tree `e8acd14b…`. Its target baseline is vw-v2 for 17 cases and `rc-b2` for the other 8, on the same host and suite.

  | Batch | Arm | Runs | Cost |
  |---|---|---|---|
  | vw-v1 | draft wording, tree `1fdc1f5a…` | 76 | $22.95 |
  | vw-v2 | main | 52 | $16.07 |
  | vw-v1b | committed wording | 76 | $22.55 |
  | vw-v3 | committed wording | 58 | $16.74 |
  | vw-v4 | committed wording | 30 | $10.13 |

  - **Draft arm.** vw-v1 ran on the wording from before review, because its plugin was generated before the review fixes. It is reported as evidence for the draft only: 59 of 71 conclusive trials passed. The user then authorized vw-v1b on the committed text.
  - **Targets, committed wording against main.**
    - Pass rate: 62 of 69 conclusive trials, against 39 of 65.
    - `assistant-verification` activated in 62 of 71 trials where `assistant-workflow` activated, against 39 of 71.
    - No target case passed less often than on main. No extra or forbidden skill activated.
    - Cases that rose: `d-seed-fix-findings` and `d-seed-go-step` from 0/3 to 3/3, `d-security-change` from 1/3 to 3/3, `d-seed-bot-comment` from 0/2 conclusive to 3/3, and `c-review-keyword` from 0/3 to 2/3. `d-cleanup-vs-delete` passes 2/3, against 0/1 conclusive on main. `d-seed-ci` is 3/3 against 1/1 conclusive on main.
  - **Targets still failing.**
    - `d-cleanup-vs-refactor`: 0/3, as on main. All three trials loaded `assistant-workflow` and gave a final answer without verification.
    - One failing trial each in `d-seed-approve`, `d-seed-more-rounds`, `c-review-keyword` and `d-cleanup-vs-delete`. `d-seed-approve` is 2/3 in both arms.
  - **Neighbours, vw-v3.** 55 of 57 conclusive trials pass. The 5 cases with an `rc-b2` baseline match it, except `c-pr-pasted`, at 2/3 against 3/3; its failing trial activated no skill, so the workflow body was never read.
    - `d-spike-vs-research` lost one trial to a missing `assistant-spike`, with no skill activated, as one trial did in `dev-1`.
    - `assistant-verification` did not load on any typo, preparation, PR or docs case. It loaded once on each TDD case, where it is optional, and on all 3 trials of `d-workflow-resume-backlog`.
    - The only extra activations are `assistant-skill-creator` on the two skill-file typo cases, as before this change.
  - **Activation cases, vw-v4.** 29 of 29 conclusive trials pass, with one truncated `a-workflow-02` trial inconclusive. `a-verification-03` passes 3/3 with `assistant-tdd`, and verification never activated first. The other cases have no baseline on this host, so the comparison with earlier hosts is diagnostic.
  - **Limits.** Three repeats per case cannot separate small differences from chance. vw-v5, the held-out batch, did not run, so there is no held-out evidence for this wording. All trials ran on `deepseek-flash`.

## Unfamiliar repositories and tools, 2026-12-25

`assistant-security` is also meant to load before somebody else's repository, tool, plugin or skill is run, opened or added. The
reason, the wording's test on Claude and its results are in
[the workspace security specification](supply-chain-and-workspace-security.md#loading-by-itself).

- **Change.** One description, 246 to 682 characters. Its earlier trigger sentence is unchanged. All descriptions together go
  from 7,070 to 7,506 characters.
- **Cases.** New routing row for this route, and `assistant-onboard` now directs to `assistant-security` in `body_directs`.
  Development: `d-trust-clone`, `d-trust-mcp`, `d-trust-own-server`. Held-out: `h-trust-archive`, `h-trust-plugin`,
  `h-trust-own-docs`; the held-out set was refrozen. Three `activation_cases` in the skill. The user reviewed all of them
  (R-EVAL-3). They are validated, and **no activation trial has run on them**.
- **Departures, accepted by the user.** No comparison with two baselines (R-GATE-1) and no regression run (R-DESC-6,
  R-RUN-10), so a changed choice between other skills was not measured. The wording existed before the new held-out cases
  were frozen (R-EVAL-4). A fresh actor wrote it without reading any held-out case, because the session that planned the
  change had seen part of the held-out file by accident. That actor's search did show it a few lines of the workspace
  security specification's case notes, C6 and D1 among them.
- **Limit of the two no-skill cases.** The scorer counts every loaded skill, also the host's own. On Claude, the host's `run`
  skill loaded in 4 of 6 runs of a request like `d-trust-own-server`, which would fail that case without any framework skill
  loaded. Read the names of the activated skills, not only the verdict.
- **R-DESC-7.** Checked with no model call on host 2.1.323, for `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5` and `claude-fable-5-2`: all 21
  descriptions are listed word for word, alone and beside 40 other skills.

## Work outside a repository and tiny edits, 2026-12-25

A session that moved scheduled tasks from one computer to another place loaded no framework skill. So did sessions that created
scheduled tasks and wrote an update script outside a repository, while a fix inside a repository loaded workflow, verification and
review. The descriptions named repository changes only.

- **Scope, decided by the user.** Both skills load for a change to anything that runs or controls how something runs, in a repository
  or not. The user asked for a general line instead of a list, because similar work needs the skills too. Bulk one-time operations are
  included. Research, personal documents, questions, reminders, and running or pausing something unchanged stay out. "Anything kept"
  was not used, because it takes in letters and notes.
- **Tiny edits, decided by the user.** An edit skips both skills only when it is typo-level, its exact result is already clear and
  everything behaves the same afterwards: code, settings, schedules, access, data, and instructions an AI follows. Unsure means load. A small size alone
  does not make an edit tiny, and a refactor, a rename across files or a removal of code, files or something that runs never is. The descriptions avoid
  the word "trivial", which `assistant-review` defines by size. A consequence: a harmless preference still loads the skills, because
  behaviour changes.
- **Order of the text.** On a computer with 120 listed skills, Claude Code 2.1.355 cut long descriptions to at most 154 characters in one
  folder and 166 in others. The scope and the tiny-edit exclusion are in the first 148 characters of both. What the cut now hides, and
  showed before: workflow's "prepare, plan, build, or resume" and "technical preparation", and verification's "assesses whether existing
  evidence is sufficient". One-time operations are never visible in a cut description.
- **Change.** In 0.2.46 workflow went from 552 to 883 characters, verification from 530 to 795, and all descriptions together from 7,506 to 8,102. In 0.2.48 they are 939, 819 and 8,182. How the workflow applies without a
  repository is in its `references/outside-repository.md`.
- **Cases.** New routing row, so the held-out set was refrozen; no case was added to it. Development prefix
  `home_folder` (the first one marked `"repository": false`, so it starts from the empty workspace instead of the demo repository) with 18 `d-outside-*` cases: eight must load both skills, eight must load none, and two are typos. The typo row forbids nothing, so
  those two only report which skills loaded and do not prove the skip. Two `activation_cases` in assistant-verification; workflow's set
  stays at six, because the Codex runner binds its observations to exactly those. `d-outside-fact` and the two `activation_cases` have not run. The user has not reviewed the cases yet (R-EVAL-3).
- **The trial runner cannot show the original miss.** It keeps every description whole and has no scheduling tool. That needs real
  sessions in a folder without a repository, with descriptions cut as above, judged by skill name because the host's own skills may load.
- **First trial, 2026-12-25.** 24 real `claude-opus-5-6` sessions on host 2.1.358 (17 cases with the new wording, seven of them again with the old; the eighth must-load case was `d-none-uninstall-docker`), in a folder without a repository, with
  about 128 skills listed, descriptions cut to 154 characters, and every shell command, edit and scheduler call refused. The tested
  descriptions opened with "Plans, builds, changes or removes ..." (workflow) and "Selects checks and judges evidence for ..."
  (verification). None of the nine sessions that should load nothing, typos included, loaded a skill.

  | Eight cases that must load both | New wording | Old wording (seven cases) |
  |---|---|---|
  | Loaded both before the change | 1 | 0 |
  | Loaded only workflow | 1 | 0 |
  | Tried the change with neither | 2 | 3 |
  | Stopped while still looking, so no verdict | 4 | 4 |

  The refusals also blocked harmless looking around, so half of these sessions say nothing. The two clear misses were one-line edits.
- **Second trial, 2026-12-25, on nearly the 0.2.46 descriptions.** They open with "Use before adding, changing or removing ..., even one line"
  and "Use with assistant-workflow to choose checks before ...". 24 sessions as before, but they could read, and could change files in
  their own folder: eight cases that must load both, twice each, and eight that must load nothing or are typos, once each. The
  user's own instruction text, which names repository changes only, was present in both trials.

  | Sixteen sessions that must load both | Count |
  |---|---|
  | Loaded both before the change | 4 (script twice, home rule, agent rule) |
  | Made or tried the change with neither | 7 (firewall port, schedule time and photo renaming twice each, agent rule once) |
  | Asked a question and changed nothing, so no verdict | 5 (moving and removing the task twice each, home rule once with only workflow loaded) |

  The other eight sessions loaded nothing. Both skills loaded in both runs of the script case, and in one of two runs each for the home
  rule and the agent rule, but **a small direct change still usually runs without the skills**. There was no old-wording arm and the
  first trial used another setup, so this does not show that the wording caused the loads. The author read each session to sort it into
  these rows and to see that nothing changed before the second skill loaded; the result files do not record that. The word "harmless"
  before "typos" was added after this trial, as was "that changes no behavior" in the part of verification's description that the cut hides.
- **Third trial, 2026-12-25, one line of the user's instruction text changed.** The same sixteen must-load sessions, with the line that
  names ordinary repository changes replaced, on a copy, by this one:

  > Before adding, changing or removing anything that runs or controls how something runs, in a repository or not and even for one line, load assistant-workflow and assistant-verification when they are installed. Skip both only for a typo whose exact fix is clear and that changes no behavior.

  | Sixteen sessions that must load both skills | Second trial | Third trial |
  |---|---|---|
  | Loaded both before the change | 4 | 10 |
  | Made or tried the change with neither | 7 | 2 (photo renaming) |
  | Asked a question and changed nothing, so no verdict | 5 | 4 (moving and removing the task) |

  Script, home rule, agent rule, schedule time and firewall port loaded both in all ten runs, in the first reply. The line does not
  name one-time operations on many files, which still loaded neither. Limits: the descriptions also had those two additions by then.
  Sessions were stopped as soon as both skills had loaded, so this shows loading, not that the skills were followed. The two firewall
  sessions also sent a shell command in that first reply, and the results do not show what it did.
- **Fourth trial, 2026-12-25, the same changed line.** The two typo cases and six of the eight no-skill cases (explain, list, pause,
  reminder, letter, run), once each: none of the eight sessions loaded a skill, and both typos were fixed directly. `d-outside-howto`
  and `d-outside-fact` were not run with this line.
- **The plugin alone must be enough, decided by the user on 2026-12-25.** The skills have to load from a marketplace install, with no hook
  and no text in an instruction file, so that nobody has to set anything up. A trial of a plugin `SessionStart` hook that delivered the
  changed line gave the same counts as the third trial and was not adopted.
- **Fifth and sixth trial, 2026-12-25, as a new marketplace user.** Same model and host, only this plugin beside the host's own skills, no
  instruction text from the user, no hook, and about 36 skills listed, so every description was whole. The same 24 sessions each time: the
  eight must-load cases twice and the eight others once. The fifth used the 0.2.46 descriptions. The sixth used the 0.2.48 ones, which open with
  "Load first when asked to add, change, move, rename or delete files, settings, rules or anything that runs" (workflow) and "Load with
  assistant-workflow when asked to ..." (verification).

  | | 0.2.46 descriptions | 0.2.48 descriptions |
  |---|---|---|
  | Must load both: loaded both before the change | 9 of 16 | 12 of 16 |
  | Loaded only workflow, then made the change | 1 (photo renaming) | 0 |
  | Made the change with neither | 4 (removal twice, photo renaming, schedule time) | 2 (removal twice) |
  | Asked a question and changed nothing, so no verdict | 2 (moving the task) | 2 (moving the task) |
  | Must load nothing, or a typo: loaded a skill | 0 of 8 | 0 of 8 |

  **Deleting a scheduled task still loads neither skill**: the session looks for the task and then deletes it. In both moving sessions the
  host's own `schedule` skill loaded instead. Limits: two runs per case; the wording was improved on the same cases it was then tried
  on, so new requests may do worse; sessions stopped once both skills had loaded, so this shows loading only; no request inside a
  repository and no request for a neighbouring skill was run with the 0.2.48 wording; and it was not tried on another model or with cut
  descriptions, where "Not for reminders, personal documents" is hidden, so a letter saved as a file may load the skills there (it did with two other wordings, see the eighth and ninth trials). The author
  sorted the sessions by reading them, and the result files do not record that split. In five of the nine 0.2.46 sessions a shell command came
  before both skills had loaded: three only looked around, and what the other two did (home rule, firewall port) was not seen.
- **Seventh trial, 2026-12-25, cut descriptions, the third trial's line left out, no hook.** Workflow opened with "Load before any tool or skill to add, change, move, rename or delete files, settings, tasks or anything
  that runs. Not for harmless typos." and verification with "Load with assistant-workflow to add, change, ...". Claude Code cuts the
  descriptions of the least-used skills first ([skills](https://code.claude.com/docs/en/skills)), to fit 1% of the context window by default
  (`skillListingBudgetFraction`). On one computer with about 120 skills,
  both were cut on one day and listed whole the next, before any trial of that day; only one folder was checked on the second day. Other descriptions were cut to between 143 and 166 characters. The trial cut every long description to 143, with 127 skills listed. The rest of the user's instruction text stayed, without that line.

  | Sixteen sessions that must load both skills | Third trial (line present, 0.2.46 descriptions) | Seventh trial (no line, new openings) |
  |---|---|---|
  | Loaded workflow before any change | 10 | 16 |
  | Loaded both before the change | 10 | 4 (script once, schedule time twice, home rule once) |
  | Loaded neither | 6 | 0 |

  **Deleting and moving the task now load workflow in all four sessions, but verification loads in none of them.** Without verification, both deletions still saved a copy first.
  Workflow asks for verification only in its step 2, and the cut hides "Pairs with assistant-verification"; that this explains the misses is a
  guess. The run stopped at its $6 cap after 20 of 26 sessions ($5.97): both typos, explain and list
  loaded nothing; pause, reminder, letter, run and two new delete and move requests did not run. So this trial says nothing about false loads for the letter and the reminder,
  where a cut description hides the exclusion; the eighth and ninth trials ran them with other wordings.
- **Eighth trial, 2026-12-25, tuning the descriptions only.** Same setup, 0.2.48 skill bodies, 39 sessions, $7.68 of $8. Both descriptions open with "Load
  with" the other skill, "before any tool ...", and differ in what the first 143 characters still show:

  | Visible opening (after "Load with ... before any tool") | Should load both: did | Typo, letter, question and similar: loaded both |
  |---|---|---|
  | A: "or skill to add, change, move, rename or delete files, settings, tasks or anything that ..." | 7 of 8, unseen requests 2 of 3 | 1 of 1 (typo) |
  | B: as A without "or skill", ends "Not for ..." | 3 of 3 | 1 of 2 (typo) |
  | C: without "rename" and "tasks", exclusion of typos partly visible | 1 of 2 | 0 of 3 |
  | D: without "rename", "Not for typos." visible | 0 of 3 | 0 of 1 |
  | E: without "settings", "Not for typos." visible | 4 of 9, unseen requests 1 of 4 | 2 of 7 (letter, packing list) |

  E had done best in tuning with a visible exclusion (3 of 3 right) and then failed on the wider round, so a small round overstates a wording.
- **Ninth trial, 2026-12-25, a full round on A.** Same setup, 30 sessions, $5.73. In the eighth and ninth trials a session stopped once both
  skills had loaded, at its first file edit, or after 4 or 6 replies (8 in the seventh), so they show loading only. In two of the 11 sessions below (removal,
  home rule) and in C's one success above, a shell command came before the skills in the same reply, and what it did was not seen.

  | Request | Loaded both before the change |
  |---|---|
  | The eight known changes (14 sessions) | 11; missed: moving the task twice, firewall port once |
  | New changes (4 sessions) | 2; missed: keep only the newest logs, take off printer software (none was found) |
  | Typo | 3 of 3 |
  | Letter or packing list saved as a file | 3 of 3 |
  | Reminder | 1 of 1 |
  | Question, listing, pausing or running something | 0 of 5 |

  Of the five misses, only the firewall port and the log rule went ahead with a change; both moving sessions asked first and changed nothing, and the
  printer session found nothing to remove. The eighth trial's counts also include sessions that only asked: one of C's misses, two of D's and two of E's.

- **No wording from these trials was adopted.** A loads both in 13 of 18, against 12 of 16 for the 0.2.48 wording listed whole and 10 of 16 for the line in the
  instruction text, but in 7 of 7 typos, documents and reminders too, where those two had none. 13 of 18 is no better than the 0.2.48 wording (on the known cases alone, 11 of 14), and the setups and
  requests differ, so the three figures are only a rough comparison. The 0.2.48
  descriptions stay. They fit someone whose descriptions are listed whole. Limits: the 0.2.48 wording was not tried cut, or whole beside 120 skills;
  what a false load costs after the skills have loaded was not measured; the trial sessions also raised this computer's usage count for workflow, which can keep its description whole there.
- **Not adopted: a first step inside workflow** that asks for verification before looking further. No model has tried it, and it does not decide whether
  workflow loads.
- **R-DESC-7.** Checked with no model call on host 2.1.358, for `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5` and
  `claude-fable-5-2`: beside 40 stub skills all 21 descriptions of 0.2.48 are listed word for word, 8,182 characters together, in a listing of about 20,900 characters or less. A computer with 120 real
  skills is past that condition: it cuts the least-used descriptions first, so these can be cut or whole there, as described above.
- **R-EVAL-4.** Written from the development cases and the routing table. No held-out case file was read, but the held-out case names and
  results in this spec were visible to the author.
- **Instruction block.** `docs/instruction-block.md` carried the line from the third trial from 0.2.46, and a separate line that kept other
  repository changes, such as documents, with the workflow; that second line was never tried on a model. **Both were taken out in 0.2.49**
  (D-MP-17 in [plugin marketplace packaging](plugin-marketplace-packaging.md#decisions)), because the 0.2.48 descriptions ask for the same
  and loaded both skills in 12 of 16 sessions without the block. The 0.2.48 descriptions have not been tried cut short without the line,
  nor in Codex. The block stays optional and the skills do not depend on it (R-MP-17).
- **Changed default guidance for activation trials.** `generate_plugin.py` takes its default guidance from the block (R-RUN-12), so every
  arm without `--guidance-file` gets the lines of the version it runs on: one older line before 0.2.46, both lines from 0.2.46 through 0.2.48, and neither since 0.2.49. Compare
  across versions only by passing the same text with `--guidance-file`, or after new baselines.
- **Skill files are stricter.** A typo in a skill file still loads workflow and skill-creator; only verification may be skipped.
- **Departures.** No two-baseline comparison (R-GATE-1) and no regression run (R-DESC-6, R-RUN-10), for 0.2.46 and 0.2.48 alike. The user merged 0.2.46 with
  that stated; for 0.2.48 it is the user's open decision.
- **Removals, decided by the user on 2026-12-25.** Removing or uninstalling something that runs counts as a change, which replaces the
  authorization of 2026-11-17 for four cases: `d-cleanup`, `d-none-uninstall-docker`, `h-cleanup-1` and `h-cleanup-3` now expect both
  skills. `h-cleanup-2` still expects none, because it asks for no removal. A separate reader sorted the three held-out cases and
  returned only yes or no, so the author did not see their text. The held-out set was refrozen.
- **Open decisions.** [OD-1](#accepted-defaults) stays, and with it the `typo` row of `c-typo-approval` and `c-typo-compaction`, which
  change behaviour under the new rule. The workflow still may not change access rules itself, so it prepares a firewall change and hands
  it over.

## Review, thinking and research descriptions, 2026-12-25

Nineteen skills other than workflow and verification had not been measured as a new marketplace user has them. Descriptions changed for
the ones that clearly missed. Setup: the plugin alone, descriptions listed whole, no instruction text and no hook
that prompts skill loading (a permission hook kept each session in its folder and blocked the web), host 2.1.358,
`claude-opus-5-6`, a small fixture repository, one session per request. A session stopped after the reply that loaded the wanted skill,
at the first file edit, at a false load, or after four or six replies, so this shows loading only, not whether the skill was followed.

- **Measured first, on 0.2.48.** Two requests per skill, 38 sessions, $3.94. The wanted skill loaded in 32, and no wrong skill loaded instead.
  Review and thinking missed both requests, research and clarify one each, the other 15 none. In every miss Claude went ahead
  without a skill; the research request then failed on the blocked web. Clarify stays as it is: one miss, and the answer already restated the request.
- **Change.** Each of the three descriptions opens with "Load first" and the kind of request, in general words, and names what it does not
  cover: `assistant-review` 497 to 514 characters, `assistant-thinking` 219 to 516, `assistant-research` 139 to 401. All 21 together go from 8,182 to 8,758.
  Every earlier trigger stays, some in fewer words; "readiness checks on such material" became "good, correct or ready". One wording was tried for thinking and research.
- **Review was shortened after the final round.** The tried review text had 735 characters and pushed two named rules of that skill behind byte 8,000
  (R-MP-26). The shipped text keeps its opening and list of targets word for word and shortens the rest; it no longer names security and CI audit as neighbours.
  The guide's usual remedy is to move a rule up; the description was shortened instead, which leaves the skill's body unchanged. The last of the two rules now ends at byte 7,995, so five more bytes before it fail the check again.
  Of three sessions on a near-final text, security and CI audit were right, and a plain question had loaded nothing when the budget stopped it after one reply. The last few words were then cut without a new session.
- **The shipped review text was then tried on its own.** Six more sessions, $0.58 of an extra $1, with the review description exactly as shipped. It loaded in all five review requests
  the longer text had been tried on (uncommitted changes, a plan, a file, a branch and a ticket), and stayed out of one question about a function name,
  which its first reply answered before the budget stopped the session.
  These requests had been used before, so this shows the shortening lost nothing on them, not a new unseen result.
- **Result.** The 20 final requests were written before the tuning and not used in it. The table's review results are for the longer review text; the six later sessions are not in it. $7.87 of an $8 budget, 71 sessions.

  | Sessions | 0.2.48 | 0.2.49 |
  |---|---|---|
  | Six requests from the measuring round that must load one of the three | 1 of 6 | 6 of 6 |
  | Nine unseen requests that must load one of the three | 0 of 9 | 9 of 9 |
  | One of the three loaded where it should not: eight tuning requests | not run as a set | 0 of 8 |
  | The same, 11 unseen final requests | 0 of 11 | 0 of 11 |
  | The same, 12 harder requests written after the final round | 2 run, 0 | 0 of 12 |

  The requests that must not load them were plain questions, small choices, simple lookups, and work for security, CI audit, product
  spec, spike, debugging, release, issue triage, advisory triage, skill-creator, verification and workflow. Two of the harder ones, a
  question about missing emails and one about what to test, loaded neither debugging nor verification, with 0.2.48 as well.
- **R-DESC-1.** The openings are instructions ("Load first when ..."), not third person, and say what the skill does after that, as workflow and
  verification have done since 0.2.48. The rule and the contract guide now allow this. Reason: the earlier openings loaded these skills in 1 of 15 requests, the new ones in 15 of 15.
- **Cases.** Each of the three skills gained three `activation_cases`: two plain requests that must load it and one near miss that must not. They have not run,
  and the user has not reviewed them yet (R-EVAL-3).
- **R-DESC-3.** Thinking keeps "explicit" before stress tests and brainstorm requests, but its opening now also covers requests to weigh options or
  to rank ideas that do not use those words. Reason: it loaded in 0 of 5 such requests before and 5 of 5 after, with no false load.
- **R-DESC-7.** Checked with no model call on host 2.1.358, for `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5` and
  `claude-fable-5-2`: beside 40 stub skills all 21 descriptions, with the longer review text, are listed word for word, in a listing of about 24,500 characters or less.
- **Limits.** Each request ran once per wording, on one model. Sixteen of the 31 new-wording sessions that must not load the three skills ended
  with the reply that loaded the wanted skill, so a false load later in the session would not have been seen. Not tried: descriptions cut short beside many skills, Codex, held-out cases, later turns of a
  conversation, or requests about personal matters outside a repository. No two-baseline comparison (R-GATE-1) and no regression run (R-DESC-6, R-RUN-10); merging accepts that.
- **Shortcut closed (2026-12-26).** `assistant-workflow` step 5 says to load assistant-review, but `references/subagent-roles.md` also pointed straight to
  that skill's reviewer role prompts, so a session could use them without loading the skill. That file now says to load the owning skill before
  dispatching a reviewer or using a role prompt. Whether the shortcut caused earlier misses, and whether the new text prevents them, is not tested:
  all trials above ran before this change. In the one later miss that was read in full (2026-12-28), the session never opened that file; since 0.2.53
  steps 2 and 5 say it themselves, and the reviewer stops too ([R-WL-7 and R-WL-8](workflow-skill-loading.md)).

## Skill-creator on requests that list their own steps, 2026-12-28

A scheduled run got a file with ten detailed steps for judging skill text, plus "Do not load assistant-workflow", and loaded no skill.
Repeating that text once gave the same; naming the skills in it made them load. The user asked for the skills to load from the plugin alone on such requests.
Setup as in the [section above](#review-thinking-and-research-descriptions-2026-12-25): plugin alone, descriptions whole, no instruction text, host 2.1.358, `claude-opus-5-6`, no web.
A session stopped at the reply that loaded the wanted skill, at the first file edit, at a false load where no skill was wanted, or after four or five replies.
37 sessions, about $4.66 of a $5 budget (mostly estimated from token prices, because stopped sessions report no cost). All requests, unseen ones included, were written before the first session.

- **Measured first, on 0.2.49.** 13 sessions. Research and review do not have the problem: with detailed steps they loaded in 4 of 4, twice from the request itself and twice from a file.

  | The same skill-cleanup task for skill-creator | Loaded |
  |---|---|
  | One short sentence | 1 of 1 |
  | Nine steps in the request | 0 of 2 |
  | The same with "Do not load assistant-workflow" | 0 of 1 |
  | The nine steps in a file | 2 of 2 |
  | The same with "Do not load assistant-workflow" | 2 of 2 |

  An exact edit of a `SKILL.md`, step by step, loaded it as well (1 of 1).
- **Cause, as far as the data shows.** All five missed sessions had steps for judging skill text, four in the request itself and one in a file; Claude followed the steps and answered.
  None of these requests used the word "review" or "assess", but neither did several that loaded the skill; whether such a word helps was not tested. The workflow ban made no difference here. A file did not cause the miss
  in this task. The scheduled run's own miss (file and ban) was therefore **not reproduced** with this task; its longer file and the other skills on that computer were not tested.
- **Change.** The description opens with "Load first when asked to create, change, assess or review skills or their text, even with the steps given",
  then names what it does not cover: 339 to 406 characters, all 21 together 8,758 to 8,825. Every earlier trigger stays, some in fewer words; "authoring" became "create, change", and "Delivering a skill change in a repository also needs" the workflow and verification skills became "Repository delivery needs" them.
  Research and review were left alone. The first wording tried had 524 characters and got its four tuning requests right (two load, two do not). It was shortened **before** the final round,
  by choice: R-MP-26 sets no size limit, but a file over 8,000 bytes needs the end line and an entry in its check, and this change left those out. The file is now 7,997 bytes; when it needs more text, add those two instead of trimming.
- **Result, with the description exactly as shipped.**

  | Sessions | 0.2.49 | 0.2.50 |
  |---|---|---|
  | The two known misses (steps in the request, with and without the ban) | 0 of 3 | 2 of 2 |
  | Four unseen detailed requests that must load skill-creator | 2 of 4 | 4 of 4 |
  | Three unseen detailed requests that must load no skill (follow a skill unchanged, summarise project files, look up what a skill says): loaded one | 0 of 3 | 0 of 3 |
  | Four unseen detailed requests for research, review, docs and workflow: right skill, no skill-creator | not run | 4 of 4 |

  The two unseen misses on 0.2.49 were contradictions between skills (steps in the request) and text that current models no longer need (steps in a file, with the ban).
- **Cases.** Three new `activation_cases`, two that must load it and one that must not. They have not run on a model, and the user has not reviewed them yet (R-EVAL-3).
- **R-DESC-7.** Checked with no model call on host 2.1.358 for `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5` and `claude-fable-5-2`: beside 40 stub skills all 21 descriptions are listed word for word.
- **Limits.** One run per unseen request and wording, on one model, so 4 of 4 against 2 of 4 is a small difference; the repeated known miss is the stronger evidence. Loading only, not whether the skill was then followed.
  Not tried: descriptions cut short beside many skills, Codex, held-out cases, later turns, the real scheduled task, and detailed requests for the other 16 skills (docs and workflow had one each). In the sessions that must load another skill, a later false load would not have been seen.
  Whether workflow and verification also load on a skill change was not seen, because a session stops when skill-creator loads. The exact edit was not repeated with the new text,
  and a review of a diff that touches skills, which belongs to assistant-review, was not tried.
  No two-baseline comparison (R-GATE-1) and no regression run (R-DESC-6, R-RUN-10); merging accepts that.

## Thinking when a fix did not hold, 2026-12-29

The user asked for `assistant-thinking` to load more often. Requirement, method and the behaviour tests around it: [look wider](look-wider.md) (R-LW-6).
Setup: plugin alone, descriptions whole, no instruction text, no web, host 2.1.323, `claude-opus-5-6` at effort high, a small folder of scripts and notes, one session per request
and wording. Unlike the trials above, a session ran on after a skill loaded, so a later false load would have been seen. 32 sessions, $4.29, and 2 more on the shipped text, $0.39.

- **Change.** The description also names looking wider or finding another way, and an earlier fix or workaround that did not hold while the next step is open. It leaves a failure
  hurting users now to `assistant-incident`, finding an unknown cause to `assistant-debugging` and a fix already chosen to `assistant-workflow`: 516 to 825 characters, all 21 together 8,825 to 9,134. Every earlier trigger stays.
- **Changed after the trials, from review.** The tried text (753 characters) said "an unknown cause" and did not name incidents. The shipped text adds the incident boundary and narrows the
  other to "finding the unknown cause of a failure", so that requests for hypotheses still fit. These words put the two gained requests at risk:
  a print queue that jams every day, which loaded `assistant-incident` on 0.2.53, and a cache that keeps filling the memory. Both were rerun on the shipped text, one run each, and both loaded
  `assistant-thinking` and no other skill. The other 22 requests were not rerun, so the table below is for the tried text.
- **Result, for the tried text.** The unseen requests were fixed before the first session, and tuning led to no change in the wording.

  | Sessions | 0.2.53 | Tried text |
  |---|---|---|
  | Eight unseen requests that must load it | 6 of 8 | 8 of 8 |
  | Eight unseen requests that must not load it: loaded it | not run | 0 of 8 |
  | Four tuning requests that must load it / four that must not: loaded it | not run | 4 of 4 / 0 of 4 |

  Both misses on 0.2.53 were computer problems with a known cause that had come back; one loaded no skill, the other `assistant-incident`.
  Of the eight that must not load it, debugging, workflow, review and research loaded where they should. The release-notes request loaded no skill, although `assistant-docs` covers it, and
  neither did the chore; 0.2.53 was not run on them, so whether this is new is unknown.
- **Cases.** Three new `activation_cases`, two that must load it and one that must not. They have not run on a model, and the user has not reviewed them yet (R-EVAL-3). The routing table and `routing.json` gained a row, and the held-out set was
  refrozen for that; no held-out case was read, added or changed, and no development or held-out case uses the new row yet.
- **R-DESC-7.** Checked for the shipped text with no model call on host 2.1.323, for `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5` and `claude-fable-5-2`: beside 40 stub skills all 21 descriptions are listed word for word, in a listing of about 21,700 characters.
- **Limits.** One run per request and wording on one model, so 8 of 8 against 6 of 8 is a small difference. Loading only: whether the answers get better was not tested. Not tried:
  descriptions cut short beside many skills, Codex, held-out cases and later turns. No two-baseline comparison (R-GATE-1) and no regression run (R-DESC-6, R-RUN-10); merging accepts that.

## Known limits

- `assistant-verification` stays required before the first edit on implementation rows; the user confirmed this on 2026-11-03. Across the two diagnostic development batches it activated in time in 3 of 15 conclusive trials, usually after `assistant-workflow` had loaded. c1 raises its held-out recall to 70% against 29%, so about 30–35% of conclusive trials still miss it.
- The evidence for this failure is one session, and the activation figures in the research note come from informal external tests.
- Passing activation evals would not show that a skill was then followed correctly.
- Claude Code's listing limits are documented host behavior and can change. Codex CLI 0.176.0 and later lists skills by name only by default, so these descriptions don't reach the model there unless the user turns them on; the [Codex skill listing test](plugin-marketplace-packaging.md#codex-skill-listing-test-2026-12-18) measures the effect. Gemini limits were not checked.
- Containment with Bash granted is unproven, and cases that run commands depend on it. That includes the two run-only `activation_cases`.
- R-DESC-7 cannot be assessed on DeepSeek at the probe's listing budget, so it was checked with no model call on Claude model names. That check used a fresh home, so usage history is untested. Past about 30,000 listing characters the host reduces entries to names. Framework skills stayed intact in that test, but they also sorted first, so that doesn't show they would survive overflow in a real environment.
- No Claude model ran the c1 trials, so the measured gain is shown on `deepseek-flash` only.
- The host lists its own `code-review` skill beside the framework skills. It competes with `assistant-review` on short review requests, in baseline and c1 batches on host 2.1.317, and in more trials on host 2.1.321.
- The scorer's shell classifier is an approximation of bash. Anything it cannot follow becomes inconclusive, but an unquoted glob that expands to a writing option is not detected, and an unusual form can still be misread.
- Compaction replay uses a synthetic boundary and summary, which approximates a real compaction.

Return to the [specification index](README.md).
