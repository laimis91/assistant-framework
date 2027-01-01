# Assistant Framework

A Personal AI Assistant framework for developers. 21 first-class `assistant-*` skills: structured workflow, clarification, product specs from an idea, releases with a tested way back, live incident response and blameless postmortems, triage of user bug reports and support tickets, observability design and alert audits for services and offline products, conditional TDD, debugging, thinking tools with option generation, research, disposable feasibility spikes, security analysis, advisory triage, documentation generation, codebase onboarding, CI and test-protection audit, review automation, skill creation, evidence-based verification selection and assessment, and exploratory UI QA.

> **Global instructions changed in 0.2.62 (2027-01-01, block version 2).** New: the AI explains in plain English by default, and the block is much shorter. [Copy the new text](docs/instruction-block.md) if you use the block. The skills work without it.

## Documentation

Start with the [documentation map](docs/README.md) for task-specific guides, [durable specifications](docs/specs/README.md), evaluation instructions and historical context. Update the affected spec and guide alongside relevant features and fixes; development plans and execution state stay local and Git-ignored.

## What it does

1. **Structured Workflow** — adaptive Discover > optional Plan > Build > Review > Document flow with bounded repair and evidence-gated handoff
2. **Clarification** — Converts ambiguous, fragmented, or multi-intent prompts into an executable brief
3. **TDD** — Red-Green-Refactor with verification gates at each transition, when requested, required by project policy, or selected for checks
4. **Debugging** — Evidence-first root-cause workflow: reproduce, hypothesize, isolate, fix, verify
5. **Thinking Tools** — On-demand structured reasoning (first principles, multi-perspective debate, stress testing, etc.) and option generation: quick improvement scans and explicit brainstorms with qualitative ranking
6. **Research Tools** — Source-backed research with verified links, claim-specific evidence quality, and explicit conflicts and gaps
7. **Security Analysis** — STRIDE threat modeling, OWASP code review, CVE dependency audit, attack surface mapping, checks before a package is added or an unfamiliar repository is run, agent/installer/release boundary companions, and advisory triage with a shipped-release close bar
8. **Documentation** — Creates or updates API docs, architecture docs, README, changelogs, migration guides and code explanations written into docs or comments, from source truth
9. **Onboarding** — Systematic codebase learning: maps structure, identifies patterns, and reports actionable project orientation
10. **Review Automation** — Evidence-bounded review/fix/re-review with fresh independent passes; the last round decides how large the next one is, and there is no round ceiling while a must-fix is open
11. **Skill Creation** — Creates focused instructions, with schemas when a real consumer needs them
12. **Verification** — Selects proportionate checks and techniques, applies TDD only when appropriate, and assesses whether evidence supports the claim.
13. **Feasibility Spike** — Answers one feasibility question with a small disposable experiment and a control, returning validated, partial or invalidated, or inconclusive when the test itself failed, without authorizing production changes
14. **Exploratory UI QA** — Explores a running UI through the available browser tools and reports reproducible issues with severity and tested, not tested and blocked coverage; acceptance stays with the QA Evaluator

## Install from the marketplace

This repository is a plugin marketplace for Claude Code, Claude chat and Codex. It ships one plugin, `assistant-framework`, with every skill in `skills/`.

**Claude Code** (CLI and the desktop app's Code tab):

```bash
claude plugin marketplace add laimis91/assistant-framework
```

```bash
claude plugin install assistant-framework@assistant-framework
```

Inside a session the same commands are `/plugin marketplace add laimis91/assistant-framework` and `/plugin install assistant-framework@assistant-framework`. Auto-update is off for third-party marketplaces: turn it on under **Marketplaces** in `/plugin`, or update by hand with `claude plugin update assistant-framework@assistant-framework`. Plugin skills are namespaced, so `assistant-workflow` runs as `/assistant-framework:assistant-workflow`; skills still activate from their descriptions.

**Codex** (CLI and app):

```bash
codex plugin marketplace add laimis91/assistant-framework
```

Then install `assistant-framework` from the Plugins Directory in the Codex app, or with the CLI. Refresh with `codex plugin marketplace upgrade`.

**Turn skill descriptions on in Codex.** Since 0.176.0, Codex CLI shows the model only the names of your skills by default. These skills say when to use them in their descriptions, so many don't start on their own: in [our test on DeepSeek Flash](docs/specs/plugin-marketplace-packaging.md#codex-skill-listing-test-2026-12-18) half of the requests that should load a skill didn't, and plain change requests never loaded the workflow skill. With descriptions on, nearly all of them did. OpenAI models weren't tested. Run this, then restart Codex:

```bash
codex features disable omit_skill_descriptions
```

It writes `omit_skill_descriptions = false` to the `[features]` section of your Codex `config.toml`.

If you can't change that setting, start a skill yourself: type its full name with a `$`, for example `$assistant-framework:assistant-review`.

Codex Cloud doesn't use a plugin installed only on your computer; see [Cloud sessions](#cloud-sessions).

**One copy of each skill.** Remove a manual install (below) before installing the plugin, so the same skill is not loaded twice. If you also add the plugin to your claude.ai account, see [Claude chat skills](#claude-chat-skills).

**Agents are optional.** The plugin does not ship the subagent definitions in `agents/`. Without them, Workflow builds hands-on and gives each formal reviewer the role prompt shipped in the owning skill (`references/roles/`). You can copy `agents/claude/*.md` into `~/.claude/agents/` or `agents/codex/*.toml` into `~/.codex/agents/`, or use your own subagent setup. Copies don't update by themselves: copy them again after an update. Copies from before 0.2.62 still name a file that now only points to the rules.

**Releases.** The plugin version comes from `version.txt`. Marketplace installs in Claude Code and Codex get a new copy only when that version changes, so a release bumps `version.txt` and runs `tools/skills/sync-plugin.py --apply`. The editable source stays `skills/`; the contract suites fail when `plugins/assistant-framework/` drifts from it.

### Claude chat skills

Claude chat on the web, desktop and mobile apps gets the skills from the same marketplace. On claude.ai, open the plugins page (**Customize → Plugins**, or **Plugins** if your sidebar shows it), select **Add → Add marketplace**, enter `laimis91/assistant-framework`, then add the `assistant-framework` plugin. Skills need code execution, so keep it turned on in Settings.

New releases reach your account when the marketplace syncs. Select **Check for updates** on the marketplace to pull one now, or turn on **Sync automatically**.

A plugin on your claude.ai account also syncs into Claude Code (v2.1.273 or later). If the plugin is installed in Claude Code from the marketplace too, Claude Code loads that install and reports the synced copy as not loaded, so one copy runs. To turn off only this synced copy, run `claude plugin disable assistant-framework@synced`; setting `syncClaudeAiPlugins` to `false` in your Claude Code user settings stops the sync of every claude.ai plugin into that machine's terminal sessions.

If you uploaded the chat skill ZIPs from an earlier release, delete those uploaded skills from your claude.ai account, so they do not run next to the plugin's copies.

### Cloud sessions

A plugin installed only on your computer doesn't reach cloud sessions.

- **Claude Code:** add the plugin to your claude.ai account as described in [Claude chat skills](#claude-chat-skills), then start a new cloud session.
- **Codex Cloud:** it uses the plugins enabled for your ChatGPT account in the current workspace. OpenAI lets a workspace admin import a GitHub marketplace such as this repository. We haven't tried that with this plugin yet, and whether a personal account can add it is not confirmed.

### Optional instruction block

You don't need this block to use the skills: every rule a skill needs ships with the plugin, and a plugin update never requires a change to your instruction files.

The block adds three things that also work when no skill is loaded: explanations in plain English, a reminder to use a matching skill, and short working rules. When its text changes, the notice at the top of this page says so. [The block's page](docs/instruction-block.md) lists the versions and what changed.

If you pasted an older block, replace it once or delete it: it is long and repeats rules that now ship with the skills. If you have unattended runs, first put the setup text under [Common guidance and unmatched activities](#common-guidance-and-unmatched-activities) in each run's setup.

In Claude Code the skills mostly start without it. Small trials of version 0.2.48, on one Claude model with only this plugin added and no block, gave:

- Workflow and verification both loaded in 12 of 16 sessions: eight changes outside a repository, each tried twice. Deleting or moving a scheduled task loaded neither ([details](docs/specs/skill-activation.md#work-outside-a-repository-and-tiny-edits-2026-12-25)).
- The other 19 skills loaded in 32 of 38 sessions. Version 0.2.49 rewrote three of the four descriptions that missed ([details](docs/specs/skill-activation.md#review-thinking-and-research-descriptions-2026-12-25)).
- Not tested: these descriptions cut short, which Claude Code can do when many skills are installed. If you have many, [the block's page](docs/instruction-block.md) has a line to add.

In Codex with only skill names listed, the block helped in our test while it still told Codex to use the workflow skill. Since 0.2.49 it doesn't, and the shorter block has not been tested there; [the block's page](docs/instruction-block.md) has the line you can add.

To use the block, paste it from [docs/instruction-block.md](docs/instruction-block.md) into `~/.claude/CLAUDE.md` or a project's `CLAUDE.md` (Claude Code), or `~/.codex/AGENTS.md` or a project's `AGENTS.md` (Codex). If you set `CLAUDE_CONFIG_DIR` or `CODEX_HOME`, use the same file in that folder instead. Nothing writes it for you.

### Optional C# design rule

The workflow loads its design guide (`references/prompts/solid-principles.md` in assistant-workflow) whenever it plans or builds code. To apply the same standard when Claude Code edits C# without the workflow, add a personal rule. Claude Code loads a rule with `paths` whenever it reads, writes or edits a matching file; plugins cannot install rules, so nothing writes it for you. Save as `~/.claude/rules/csharp-design.md`, or in the `rules` folder of your `CLAUDE_CONFIG_DIR` if you set one:

```markdown
---
paths:
  - "**/*.cs"
---

# C# design standard

- One responsibility per class. Behaviour collaborators and I/O, time, randomness and engine APIs are used through interfaces.
- No enum, string, flag or type check chooses behaviour: one class per kind behind a shared interface, or data when kinds differ only in values.
- A single variant gets its interface and one implementation. Add a factory, registry or selection setting only when a second variant exists or is requested.
- Before adding a kind to code that switches on a type code, refactor it first without changing behaviour, then add the new class.
```

Codex has no path-scoped rules; put the same lines in `~/.codex/AGENTS.md` or a project's `AGENTS.md` if you want them always loaded.

## Moving from a manual install

The manual installers (`install.sh`, `install.ps1`), the uninstallers and the `assistant-cleanup` skill were retired on 2026-11-17; the marketplace is the only supported channel. Gemini CLI and the Codex `codex-rules/` execution rules are no longer supported. Remove an earlier manual install by hand, in this order, before installing the plugin:

1. Remove Assistant Framework hook registrations: entries whose command points into `~/.claude/hooks/assistant/` in `~/.claude/settings.json`, and into `~/.codex/hooks/assistant/` in `~/.codex/hooks.json`.
2. Delete the framework skills and hook shims, `~/.claude/skills/assistant-*` and `~/.claude/hooks/assistant/`, and the framework's own entries in the shared folders, leaving anything else there in place:
   - in `~/.claude/tools/`: `evals/`, `patterns/`, `progress/`, `skills/`, `framework-ownership/` and `smoke-test-codex-agents.sh`, plus, from older releases, `change-impact/`, `cognitive-complexity/`, `memory-graph/`, `cleanup-memory-graph.sh`, `cleanup-memory-graph.ps1` and `plugins/sync-plugin-skills.sh`;
   - in `~/.claude/docs/evals/`: the entries that this repository's `docs/evals/` folder holds.

   Do the same under `~/.codex/`. On Windows Codex, also check `~/.agents/skills/assistant-*` and `~/.agents/tools/change-impact/` and `progress/`.
3. Remove the block between `<!-- ASSISTANT_FRAMEWORK_AGENTS_MD_START -->` and `<!-- ASSISTANT_FRAMEWORK_AGENTS_MD_END -->` in `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`, or replace it with the [optional instruction block](#optional-instruction-block).
4. Delete installed framework agents (`~/.claude/agents/*.md`, `~/.codex/agents/*.toml` with the names in `agents/`) unless you keep them deliberately, and `~/.codex/rules/workflow.rules`.

For Gemini CLI, delete `~/.gemini/skills/assistant-*` and the same framework entries in `~/.gemini/tools/` as in step 2.

## Skills

Only tracked `assistant-*` directories are first-class release skills.

### assistant-workflow
Core development pipeline: idea-to-action decomposition, discover, proportional planning, build and verification, independent review, bounded repair, and evidence-backed documentation. It covers repository changes and, anywhere else, changes to what runs or controls how something runs, such as settings, scheduled tasks and automations ([how it applies there](skills/assistant-workflow/references/outside-repository.md)). A typo-level edit whose exact result is clear and that changes no behavior needs neither this skill nor assistant-verification.

| Pattern | Use | Combine with |
|---|---|---|
| Linear | One focused change with dependent steps; scale planning and review to risk. | Goal-driven checks and fresh review; a low-risk local change may use the direct lightweight path. |
| Skill-driven | A recurring task has a matching installed skill. | Any other pattern; the skill supplies the method. |
| Parallel | Independent work can progress together. Source-changing packets remain sequential in a shared or unknown workspace; overlap requires runtime-proven isolated workspaces. | Goal-driven integration: dependents wait for VERIFIED prerequisites, then full-scope validation precedes fresh review; due integration checks remain mandatory for one or multiple canonical packets. |
| Goal-driven | Acceptance checks must remain the completion condition through repair. | Linear, skill-driven, or parallel execution; bounded repair escalates instead of claiming false completion. |

For dependency-shaped uncertainty, the workflow defaults to
`uncertainty_shape=bounded`: size alone does not activate progressive Discover.
It enters that substate only when a predecessor decision must unlock an
outcome-shaping unknown. `assistant-clarify` owns prompt-level ambiguity, so
precise requests stay in the ordinary flow without duplicate ceremony.

When a better route than the method you named exists, the workflow asks first
only if your method would miss the result or do harm, the better route changes
what gets built, or either is hard to undo. For a small difference it leaves a
short note and builds what you asked for
([details](docs/specs/question-the-approach.md)).

Sentinel checks (`references/sentinel-checks.md`) run during work the
workflow already does and stay silent on a clean project: a vulnerable
dependency the change uses (Inspect), a data or API removal shipped with the
code that stops using it (Plan), a new code path with no log or metric
(Review), and finished user-facing work with a deploy or publish path
(Handoff, which names `assistant-release`). A failure hurting users now stops
at Inspect with a card recommending `assistant-incident` to mitigate first;
`assistant-debugging` runs the same check before reproducing.
Progressive Discover is a no-execution boundary; any mutation must use a
separate approved workflow and returned evidence. Once the route is clear, it
returns through bounded Discover to the normal Requirement Acceptance Map and
phase gates.

When a task changes a meaningful boundary, data lifecycle, public contract,
resource target, extension seam, or has genuinely competing designs, workflow
creates a conditional **Architecture Decision Pack**. It is source-backed and
freshness-checked, captures semantic interface types and justified primitive
exceptions, checks control/early exit, ownership/disposal, bounded resources,
extension registration, and a representative path before premature abstraction,
makes quality claims falsifiable with workload/budget/measurement, and travels
through the plan, task handoff, and independent review. It does not
add a permanent architect agent or force architecture ceremony onto local work.

### Shared-change impact

Behavior-bearing work records a compact local/shared/unresolved assessment before
choosing verification scope. Triggered shared-impact work records
assistant-review's expanded-work checklist (no script or runtime) and carries the
same artifact identity through workflow, debugging, and review. Discovery may
report gaps; completion also needs actual current verification and the existing
assistant-review manifest/coverage result, and the fresh independent reviewer
checks the checklist result against the diff. The checklist covers supplied
bounded evidence, not a universal runtime dependency graph. Shared fanout alone
does not add Architecture Decision Pack, strict-lane, or QA requirements.

For multi-slice work, Assistant Workflow uses descriptive outcome-oriented
packet identifiers rather than ordinal-only labels, explicit dependencies, and
optional native subagents only for independent packets.

The architecture is an adaptive loop implemented through native skill routing;
there is no installed lifecycle engine. Its conceptual states map to the public
workflow like this:

| Conceptual state | Public phase | Observable responsibility |
|---|---|---|
| ORIENT, RESOLVE | Discover | Inspect the request, repository, policy, and current task state; apply and record deterministic safe defaults, and ask only material questions with no safe default. |
| PLAN? | Optional Plan | Select `plan_mode`: `none`, `inline`, or `approval_required`. |
| EXECUTE SLICE, OBSERVE | Build | Implement one coherent slice, run its explicit verification command, and record evidence before marking it verified. |
| REVIEW | Review | Independently check requirements, regressions, quality, security, and QA evidence. |
| REPAIR | Build or Review | Build repair handles implementation or verification failures under the shared semantic progress guard, followed by fresh Review. The assistant-review Review-fix loop handles review findings inside Review with revalidation and a fresh review result. |
| HANDOFF | Document | Compose `final_handoff` and developer-facing manual test guidance only after acceptance evidence exists. |

For `execution_intent != prepare_only`, `plan_mode=none` is limited to small,
local, reversible, high-confidence work with known scope. `inline` records a
short plan without an approval wait. For `prepare_only` at any size, `plan_mode=none` is the default; optional readiness planning retains evidence and next-state context only, without executable packets or downstream Pack handoffs.
For prepare_only at any size, default to `plan_mode=none` unless optional readiness planning is explicitly requested.
For `execution_intent != prepare_only`, `approval_required` applies to medium-or-larger work and to risk, policy, or
public-impact changes. An explicitly requested `prepare_only` readiness Plan is always inline and no-wait. Build owns implementation, tests, verification, and
the [common task-level stagnation guard](tools/progress/repeated-work.md),
with completed evidence retained before later blockers.
Build repair is implementation/verification-failure recovery. Review-fix work
for review findings stays within the bounded `assistant-review` loop and records
its own revalidation before a fresh review result.
Review owns independent acceptance evidence and fresh post-repair assessment;
it does not create the handoff. Document is the sole owner of `final_handoff`.
Integration fails closed when required validation is absent unless an explicit
skip reason is recorded.

Workflow consumes the canonical assistant-review Reviewer/QAEvaluator schemas
through validated result references; it does not restate those worker packets.
Reviewers must return a non-empty `reviewed_scope` alongside findings and
evidence, so a partial or differently scoped review cannot silently satisfy the
workflow's acceptance gate. The final handoff summarizes requirement coverage,
important changed areas, architecture decisions, verification evidence, manual
test steps, deviations, and remaining risks without claiming checks that did
not run.

Each canonical executable packet carries its exact selected verification procedure
(literal command argv/cwd or non-command method) and evidence requirement. Dependent slices wait for verified prerequisites. Read-only analysis
may run in parallel for independent packets with non-overlapping ownership.
Source-changing packets in a shared or unknown workspace remain sequential;
parallel source-changing packets require runtime proof of isolated workspaces.
Canonical v16 Plans use one implementation_steps collection with descriptive packet_id values. Coherent work defaults to one packet; additional boundaries require acceptance, ownership/context, prerequisite, recovery/rollout or binding protocol purpose. Stored packets reference one unchanged specialist decision and carry coordinator execution evidence. Deep worker projections cannot redefine approved work. Build runs directly in the main actor by default; native delegation is optional and chosen only for a concrete benefit. All due integrated selected/binding checks precede a newly created, independent reviewer for one or multiple packets; conditional QA/harness and exact final snapshot binding remain. The pure shipped admission helper checks current approval, graph, evidence, isolation and source-verified v12/v13/v14/v15 migration authority. Local checks do not establish native runtime consumption or efficiency; default promotion and a bounded comparative pilot remain separately gated.

For compression-safe work, the plan, its checks and their status stay in one
plan file in a folder Git ignores. After a compaction a session reopens it and the
reference for its current step before its next edit. The shared rules for every step
stand in the skill's own text, which normally comes back by itself.
Progressive, strict, harness and required-QA work also keeps a journal. Resume
reconciles that state with the newest user request and current repository
evidence before continuing; stale state never overrides either source.

Loop readiness is conditional. Ordinary day-to-day development, such as taking a work item, prompting once, waiting for implementation, and manually testing the result, stays in the normal workflow. Add `loop_readiness_assessment` only before an explicit repeat, optimization, or experiment loop outside the standard phase gates. Examples include "keep fixing build/test failures until green", "iterate on this interface until the manual checklist passes", or "optimize until a measured target is reached". A loop plan must name the verifier, stop condition, the shared progress guard, optional source-backed iteration/resource limits, retry/empty-result handling, tool-error handling, low-confidence escalation, rollback/exit action, and harness routing. Loop readiness alone does not require Done Contract, Harness Recipe, Trace Ledger, Replay Packet, Artifact Reference Ledger, or QA evaluation unless harness or QA criteria independently apply.

Triggers on: build, implement, fix, refactor, plan, create, idea

### assistant-clarify
Resolves ambiguous or multi-intent requests using available context and material questions. Carries answers forward and shows a structured brief when useful.

Triggers on: messy prompt, unclear prompt, figure out what I mean, help me structure this

### assistant-tdd
Test-Driven Development when requested, required by project policy, or selected for checks by the verification decision: Red-Green-Refactor cycle with verification gates. Bug fix pattern (reproduce → fix → protect). Integrates with workflow's build loop and review cycle.

Triggers on: TDD, tests first, test-driven, write the test first, red green refactor, or an intersecting workflow-selected TDD check

### assistant-debugging
Evidence-first debugging: reproduce or bound the failure, rank competing hypotheses, isolate root cause, apply the smallest durable fix, and verify with original reproduction plus regression checks.

Triggers on: debug, root cause, investigate failure, flaky test, failing test, production issue

### assistant-thinking
Six structured reasoning tools: clarify, perspectives, stress-test, deep-think, hypothesize, creative. The creative method also generates and ranks options: a light mode compares a few useful alternatives quickly for an improvement scan, and a deep mode expands and refines alternatives when an explicit brainstorm or the decision needs it. It reads only the local context needed to shape useful options. At high stakes, when a wrong choice would be hard to undo or could do serious harm, perspectives and stress-test also have a fresh reviewer challenge the whole recommendation, even if you did not ask. To avoid that, say that you want no subagents, and the answer then says that the challenge is missing; or say that the stakes are low.

Triggers on: weighing options, arguing for or against something, challenging a decision, looking wider or for another way, what to do next when a fix did not hold, architecture decisions, complex trade-offs, stress tests, debate, first principles, hypotheses, brainstorm, feature ideas, what if, how could we, alternatives, or what-else improvement scans

### assistant-product-spec
Takes a person with no product background from an idea to a reviewable product spec. It finds the problem behind a solution-first idea, judges value, usability, feasibility and viability and proposes a cheaper or smaller route when one fits, asks plain grouped questions with recommended answers, and writes numbered requirements with pass/fail acceptance criteria, out of scope and open decisions. Every guess is marked `[Guess]` until confirmed. It covers software, UI, physical products and hardware, and hands an approved spec to Workflow's requirement acceptance map without authorizing implementation.

Triggers on: product idea, product spec, PRD, requirements for an app, feature, device or other product before it is designed, built or ticketed

### assistant-release
Takes merged work to users and keeps a tested way back. It reads the deploy path from the repository before asking anything, writes the rollback steps before anything ships and says whether they are tested, untested or missing, checks that the previous version still runs against new data and that older clients keep working, picks the smallest stage the platform offers (canary, flag, phased store release, beta branch, device group), names who watches which signals, and recommends rolling back first when users are hurt. It has a hotfix lane that branches from the deployed tag, stops for a decision card before every deploy, publish, store submission, OTA campaign or tag, and covers offline products (desktop and mobile apps, games, firmware), where rolling back means stopping the spread and shipping a higher version. Platform references cover ASP.NET Core APIs, Blazor WebAssembly, static sites, MAUI, ESP32, MCP servers, npm, NuGet, desktop installers and game stores.

Triggers on: ship, deploy, publish, roll out, roll back, hotfix to production, risky migration before production

### assistant-incident
Guides a live incident and its postmortem for someone who has never run one. It declares early when users are harmed, sets one of three severity levels, mitigates before diagnosing (roll back, turn off the flag, move traffic, block bad input, degrade on purpose), applies one change at a time with one next step and its expected result, stops for a decision card before every production action and before each outside message, confirms recovery against a named signal, keeps a timestamped record out of tracked files, and drafts status updates on a cadence. It covers offline products and urgent user emails (stop the spread, protect user data first, ship a higher version) and suspected breaches (contain without wiping). Postmortems are blameless, with contributing causes and actions that each carry a type, owner, due date and tracking link.

Triggers on: prod is down, users affected now, outage, bad release in production, data loss, urgent user report, postmortem, incident review

### assistant-issue-triage
Turns incoming user reports (GitHub issues, support emails, app-store reviews, forum posts, hardware field-failure reports) into one verdict each: needs info, duplicate, not a bug, feature request, accepted or escalate. It screens the whole queue for security hints and users hurt now before anything else, asks reporters only for what is missing, catches regressions that look like duplicates, tries a quick safe reproduction, sets severity S1 to S4 from impact and recommends priority, and keeps private reporter data out of public issues. Replies and labels are drafted; every tracker write waits for one decision card per batch that shows each reply's exact text.

Triggers on: triage this issue, go through the new issues, a customer says X is broken, a pasted support email or store review, support queue

### assistant-observability
Decides what to measure and when to wake someone, for services and for products with no server. It classifies the product first (online service, connected or offline app, single-player game, scheduled job, library, device), starts from what users feel with about three signals and one page, proposes an SLO the person confirms, pages on fast error-budget burn rather than CPU or single errors, writes a runbook per page, and proves each alert fires before calling it ready. Offline apps get exportable logs and crash capture, games get performance budgets that fail CI, jobs get heartbeats, libraries never send telemetry. Audit mode sorts noisy alerts and names what nothing watches; check-up mode reports trends. Repository changes go through Workflow; changes in a live monitoring tool wait for one decision card per plan.

Triggers on: add monitoring, what should we alert on, too many alerts, we found out from a customer, crash reporting, performance budget, check-up

### assistant-spike
Answers one observable feasibility question with the smallest disposable probe outside tracked files. It checks source and docs first, asks once for a probe plan that binds a fresh directory and exact commands (installs, network calls, credentials and real data still ask separately), runs the decisive case plus a control, and returns validated, partial or invalidated with evidence, limits and the consequence for a real build. A run whose harness or control failed is inconclusive and gets no verdict. Its handoff to Workflow authorizes no production change.

Triggers on: spike, try out, prove whether an approach can work, feasibility experiments that only execution can settle

### assistant-research
Source-backed research with verified links, claim-specific evidence quality, and explicit conflicts and gaps. Answers about what is newest or best now are checked at release channels and dated. Selected five-lens decision briefings retain five independent lens handoffs and separate peer review.

Triggers on: answers that need current or outside information, sources or real examples, research, topic investigation, current evidence, source-backed comparisons

### assistant-security
STRIDE threat model, OWASP code review, CVE dependency audit, attack surface mapping. Before a package is added or updated, it checks the version's age (three days unless the project sets another), code that runs at install, the source and the lock file. Four companions load only when the target has that surface: agent and tool authority, installer and filesystem ownership, dependency and release provenance, and unfamiliar repositories and tools, which are read before anything in them runs. These checks guide the agent; they do not block an install. Each reported item is either confirmed (with severity) or listed under Needs validation with its blocking fact and a safe owner check, and a full audit states assessed, blocked and excluded surfaces.

Triggers on: security, threat model, audit, vulnerability, OWASP, running or adding somebody else's repository, tool, plugin or skill

### assistant-advisory-triage
Decides what to do with an incoming security advisory or vulnerability report: `close`, `keep open` or `keep open but narrow`. Reads the trust model first, proves whether the latest shipped release is affected or contains the fix (fixed on main alone never closes), checks for duplicates, keeps hardening separate, and drafts maintainer text without posting anything unless the user authorizes that action.

Triggers on: GHSA, CVE report, advisory triage, vulnerability report disposition

### assistant-review
Evidence-bounded code review: trivial/small light review uses one fresh pass plus one fresh re-review after a fix, and plan review uses one fresh pass; medium+ audits use one frozen multi-pass batch at the canonical count of two independent narrow passes, plus integration for medium scope and architecture for large scope. Review-fix work reviews the whole change twice: once as delivered and once after its fixes. After that, a must-fix or a wide change brings another review of everything, and smaller points bring a round in which one new reviewer reads only what changed since. After two such rounds in a row with only smaller points, the review stops and leaves the open ones to you. It never stops this way while a must-fix is open. Prioritizes concrete bugs, regressions, risks, and missing tests. In every code review, a defect found in one place is searched for in the rest of the change and its connected code, and the report names changed files that nobody inspected. For a value that the change works out or overwrites in an output, reviewers check that it keeps its order and reaches the right entry. A broken case is a finding. When nothing in the project shows whether the case can occur, the report lists it as an open question, with what would settle it, except when the wrong entry could belong to another customer, which is a finding. Every reviewer remark that was not fixed is listed with the reason. Skill files count as code.

A project can keep its own review rules in a `REVIEW.md`. Code reviews read it from the repository's default branch, never from the change under review. The file in the root can add checks, set how serious something is and leave out paths or topics, but it can't hide or downgrade a security or data-loss problem. One review uses one commit of that branch from start to end, and the report names it.

Put checks for one area under a heading of their own. Say when they apply, what to look at and what breaks them:

```markdown
# Review rules

## Exports

Applies to a change under `export/`, or to a value that ends up in an exported file.

- Follow one row from the input to the file. Compare its fields with the list in `docs/export-format.md`.
- Breaks the rule: a renamed or moved column that the format list does not have, or a time without its time zone.

## Database changes

Applies to a change that adds or edits a migration.

- Read the migration together with the code of the last release, which still runs while the migration does.
- Breaks the rule: a column that the last release still reads is dropped or renamed. Rate this must-fix.
```

The ratings are must-fix, should-fix and nit. Only the file in the root may set one; a `REVIEW.md` in another folder only adds checks for the files in that folder. Each reviewer gets the sections that match its files, word for word. Write the checks in `REVIEW.md` itself: the skill does not take rules from another file that it includes with a line such as `@review-api.md`.

Ask for an exhaustive review, or for all findings at once, to repeat the whole report-only code review on the same commit until a review finds nothing new (at least 2 and at most 5 times, unless you set another limit). You get one merged report that says whether the search was exhausted. Give it the findings of an earlier run and it also reports the state of each one. Add the commit that the earlier run reviewed, and each new finding also says whether it was already there or came with the update. This costs about 2 to 5 ordinary reviews.

Triggers on: is this good, correct or ready, look this over, review, fresh review, code review, review this, check the code

### assistant-docs
Documentation generation and maintenance: API docs, architecture overview, README, changelog, migration guide, and code explanations written into docs or comments. A plain chat question such as "explain this function" is answered directly. Checks source accuracy within the requested scope. A request for a diagram of existing code also routes here: the diagram draws only source-backed current elements, labels proposed ones, and states what render check actually ran. Concept sketches with no source use the general model. Prose edits follow an editing checklist that preserves meaning, technical terms and the existing voice.

Triggers on: document, write docs, update readme, changelog, API docs, architecture doc, diagram of existing code

### assistant-skill-creator
Creates, updates, or assesses concise skills. Adds contracts when an actual consumer, persisted state, validator, or user-requested schema needs a defined format.

Triggers on: create, change, assess or review a skill or its text (also when the request lists the steps), new skill, add contracts, skill contracts, scaffold skill

### assistant-onboard
Maps a codebase to the requested depth: entry points, responsibilities, commands, conventions, relevant risks, and coverage gaps. An optional size/language inventory uses `git ls-files` and counters already installed, and reports counts as orientation facts, not quality. Persists orientation only when authorized.

Triggers on: learn this codebase, onboard, get familiar with, map this project

### assistant-ci-audit
Audits CI/test discovery, fixture fidelity, child/report/final-gate failures and
maintenance value. Inspection is the default; finite authorized local diagnostics
may use disposable controlled probes. Findings recommend protection-preserving
changes and measured comparisons; they grant no repair or dispatch authority.
Use debugging for one failing test and verification for selecting checks.

### assistant-ui-qa
Explores a running web or app UI in a local or named test environment through whatever browser runtime the session has. It exercises valid, invalid and empty states and navigation in each in-scope flow, reads console and network diagnostics at loads and significant interactions, and reports reproducible issues with severity and category plus tested, not tested and blocked coverage. Production targets stay off limits, real credentials are never entered, and irreversible actions wait for approval. It gives no acceptance verdict or score: inside a required-QA Workflow task the report is `verification_evidence` for the QA Evaluator, and it does not satisfy required manual verification. Fixes go through workflow, with debugging first when the cause is unknown.

Triggers on: test this app, dogfood the signup flow, click through the settings page and report bugs, exploratory UI testing

### assistant-verification
Selects proportional verification scope, methods, and TDD applicability for changes in a repository or anywhere else something runs, then assesses observed evidence and limitations. It guides verification without running checks. Workflow consumers retain canonical typed decisions; human-only assessments can use concise prose.

Triggers on: verify a change, choose tests, test strategy, assess evidence, are these checks enough

## Tools

### Skill Validator

Source validator for first-class skill metadata and contract structure:

Requires Ruby with Psych/YAML support (`ruby -ryaml`) for contract parsing.
Its Ruby helpers read skill and contract files as UTF-8 under any locale, and a
helper that fails counts as a validation error.
The skill-eval runner requires Ruby with JSON and Psych/YAML support
(`ruby -rjson -ryaml`); per-skill response grading additionally requires
BigDecimal (`ruby -rbigdecimal`).

```bash
tools/skills/validate-skills.sh
```

By default it validates only the release inventory: tracked `skills/assistant-*/SKILL.md` skills and their `contracts/*.yaml` files.

Target a specific skill by name, directory, or `SKILL.md` path:

```bash
tools/skills/validate-skills.sh --skill assistant-thinking
tools/skills/validate-skills.sh --skill skills/assistant-thinking
tools/skills/validate-skills.sh --skill skills/assistant-thinking/SKILL.md
```

Use `--include-local` only when you explicitly want to validate every `skills/*/SKILL.md`, including local-only skill experiments:

```bash
tools/skills/validate-skills.sh --include-local
tools/skills/validate-skills.sh --include-local --list
```

### Skill Evals

Provider-neutral per-skill eval fixtures live at `skills/<skill>/evals/cases.json`
and run locally through `tools/evals/run-skill-evals.sh`:

```bash
tools/evals/run-skill-evals.sh --validate-fixture
tools/evals/run-skill-evals.sh --list
tools/evals/run-skill-evals.sh --emit-prompts /tmp/skill-eval-prompts
tools/evals/run-skill-evals.sh --responses /tmp/skill-eval-responses
tools/evals/run-skill-evals.sh --activation-results /tmp/skill-activation-results.json
```

The default eval inventory is 21 first-class `assistant-*` skills with fixtures.
Canonical first-class fixtures use schema `2.0` and include top-level
`activation_cases`: exact `{user_request, should_activate}` objects with at
least two normalized-distinct positive requests and one normalized-disjoint
nearby negative. Schema `1.0` custom/local fixtures may omit this field; when
they include it, the same shape is validated. Other schema versions are
rejected. Activation cases shape discovery
coverage only unless compared against externally observed native selections with
`--activation-results`; they are separate from response-graded `.cases` and
never SKILL.md metadata. The runner does not invoke native routing itself.
Local-only skill experiments remain opt-in through `--include-local`. Local grading is heuristic
substring-based checking, useful as a Level 4 conformance proxy but not a
replacement for semantic review. Detailed usage is in `docs/evals/README.md`.

### Optional Design-Pattern Library

The metadata-first `tools/patterns/pattern-library.sh` adapter can search a
private local collection without making it a company or repository dependency.
Configuration is deliberately opt-in and is never discovered automatically.

To configure it on one workstation:

1. Create a private configuration file outside this repository. A conventional
   location is `~/.config/assistant-framework/pattern-libraries.json`:

   ```json
   {
     "schema_version": "1.0",
     "libraries": [
       {
         "id": "design-patterns",
         "root": "/path/to/design-pattern-examples"
       }
     ]
   }
   ```

   Replace the example root with an existing directory that is not a symlink.
   Absolute roots are supported. Relative roots are resolved from the configuration file's directory.
   They are not resolved from the current working directory.
   The config supports only `schema_version`, `libraries`, `id`, and `root`.

2. Make the config path explicit in personal or project instructions so the
   workflow is allowed to use it. Do not put the library root itself in shared
   instructions. For Codex, a compact entry in `~/.codex/AGENTS.md` is:

   ```markdown
   ## Personal pattern library

   For optional design-pattern retrieval, use the explicit config at
   `~/.config/assistant-framework/pattern-libraries.json`.
   ```

3. Restrict the private config and validate it with the adapter from a checkout of this repository:

   ```bash
   chmod 700 ~/.config/assistant-framework
   chmod 600 ~/.config/assistant-framework/pattern-libraries.json
   tools/patterns/pattern-library.sh validate-config \
     --config ~/.config/assistant-framework/pattern-libraries.json
   tools/patterns/pattern-library.sh search \
     --config ~/.config/assistant-framework/pattern-libraries.json \
     --query "factory"
   ```

   A valid configuration returns `status: configured`; search returns metadata
   only and at most three results by default. No prebuilt index is required.
   The plugin does not ship the adapter, so retrieval needs that checkout.

See `docs/pattern-library.md` for index creation, bounded result limits, and the
safe explicit `show` command.

The dated eight-priority architecture, verification, and manual-testing handoff
is in `docs/assistant-framework-priority-handoff-2026-07-12.md`.

### Architecture verification status

The local P0-P4 contracts cover the adaptive-loop mapping, compression-safe
state, clarification and plan selection, bounded Build repair, independent
Review, Document-only handoff ownership, and the end-to-end ordered repair
fixture:

```bash
./tests/test-p0-p4-contracts.sh
```

The suites require ripgrep (`rg`) on `PATH` and stop with an error without it.
For the locked Draft 2020-12 evaluator checks in that aggregate, first use
Node.js 22 and run `(cd tools/evals && npm ci --ignore-scripts)`; `node_modules`
is Git-ignored, so each fresh clone or worktree needs this step. The shared
harness adds `-Ku` to `RUBYOPT` so Ruby checks read and parse UTF-8 framework text
under a non-UTF-8 locale such as `C`; it leaves the shell locale unchanged.

Pull requests and pushes to `main` also run
`.github/workflows/framework-validation.yml`, which checks the response fixture
entrypoints, runs the whole contract aggregate in one job, then runs skill and
plugin checks on hosted Linux runners.

A contract check earns its place by failing for a defect a user or maintainer
would notice: broken plugin, skill or CI structure, a lost safety safeguard,
inconsistent contracts, an eval case that stops rejecting a wrong response, or
eval tooling that grades wrongly. Checks that only pin skill wording are not
added; see [contract test cleanup](docs/specs/contract-test-cleanup.md).

The end-to-end fixture checks the observable order: implementation, focused
test pass, an exact trusted review invocation finding the seeded defect, repair,
focused revalidation pass, a fresh exact review pass, then final handoff. Its
closed-world verifier artifact binds the finding and repair to different source
hashes and records that the defect existed before repair and is absent after
repair. The runner accepts only exact trusted command forms and inspects
temporary Codex JSONL events before deleting them.

These deterministic repository checks validate the framework mechanics; they
do not by themselves prove current model behavior.
The previously recorded Terra snapshot predates the changed fixture and grader
and remains historical, non-promoting evidence. A new live promotion claim
requires fresh authorization for the exact four-call smoke and, if it passes,
separate authorization for the eight-case, three-repeat, two-variant pilot
(48 calls / 24 pairs). Every automatic and human gate in
`docs/evals/README.md` must pass.

## Structure

```
version.txt                        <- Framework and plugin version
.claude-plugin/marketplace.json    <- Claude marketplace (Claude Code, claude.ai)
.agents/plugins/marketplace.json   <- Codex marketplace
plugins/assistant-framework/       <- Generated plugin (tools/skills/sync-plugin.py); edit skills/ instead
docs/instruction-block.md          <- Optional instruction block for CLAUDE.md / AGENTS.md

skills/
  assistant-workflow/
    SKILL.md                       <- Core pipeline (always loaded when triggered)
    references/                    <- Plan templates, checklists, prompt packs
    playbooks/                     <- Project-type architecture guides

  assistant-clarify/
    SKILL.md                       <- Clarification workflow for ambiguous or multi-intent prompts
    evals/cases.json               <- Pilot provider-neutral behavior eval fixtures

  assistant-ci-audit/
    SKILL.md                       <- Bounded CI/test protection and maintenance audit
    contracts/                     <- Typed input/output, gates and progressive index
    references/                    <- Investigation and protection/cost assessment
    evals/cases.json               <- Offline defect/control and authority fixtures

  assistant-tdd/
    SKILL.md                       <- Conditional TDD (Red-Green-Refactor cycle)

  assistant-debugging/
    SKILL.md                       <- Reproduce, isolate, then fix an unknown failure
    contracts/                     <- Typed input/output, gates and handoffs
    references/                    <- Reproduction, state inspection, lifecycle and change impact
    evals/cases.json               <- Behaviour and activation eval cases

  assistant-thinking/
    SKILL.md                       <- Tool descriptions and usage guidance
    clarify.md                     <- First principles: hard vs soft constraints
    perspectives.md                <- Smallest useful set of independent viewpoints
    stress-test.md                 <- Steelman + counter-argument
    deep-think.md                  <- 8 analytical lenses
    hypothesize.md                 <- Goal-first + hypothesis plurality
    creative.md                    <- Low-probability sampling
    evals/cases.json               <- Pilot provider-neutral behavior eval fixtures

  assistant-product-spec/
    SKILL.md                       <- Problem, suitability, questions, spec rules, guess marking and Workflow handoff
    references/spec-template.md    <- Spec layout with decision summary, requirements and acceptance criteria
    references/question-guide.md   <- Plain-language question topics by product type, with defaults
    evals/cases.json               <- Provider-neutral behavior eval fixtures

  assistant-release/
    SKILL.md                       <- Discovery, way back, data and client compatibility, stages, watch, approval, hotfix lane
    references/rollout-checklist.md <- Completeness check for a release plan and the rollout items for a Large change
    references/platform-*.md       <- One reference per release target, with sources and retrieval dates
    evals/cases.json               <- Provider-neutral behavior eval fixtures

  assistant-incident/
    SKILL.md                       <- Declare, severity, mitigate first, one step at a time, record, updates, offline products, postmortem
    references/incident-record.md  <- Live record and postmortem shapes
    evals/cases.json               <- Provider-neutral behavior eval fixtures

  assistant-issue-triage/
    SKILL.md                       <- Escalation screen, completeness, duplicates, reproduction, severity, verdict, replies, batch card, queue mode
    evals/cases.json               <- Provider-neutral behavior eval fixtures

  assistant-observability/
    SKILL.md                       <- Product shape, journeys, SLO, pages and tickets, runbooks, instrumentation, privacy, proof, audit and check-up modes
    evals/cases.json               <- Provider-neutral behavior eval fixtures

  assistant-spike/
    SKILL.md                       <- Question, probe plan, control, verdict and Workflow handoff
    evals/cases.json               <- Provider-neutral behavior eval fixtures

  assistant-research/
    SKILL.md                       <- Tool descriptions and usage guidance
    research.md                    <- Direct source research scaled to the question
    five-lens-briefing.md          <- STORM-inspired decision briefing: perspective scan / contradictions / synthesis / peer review
    investigate.md                 <- Deep investigation with ethical framework
    url-verify.md                  <- URL verification protocol
    source-provenance.md           <- Source register and citation check, loaded only for substantial reports
    fetch-recovery.md              <- Bounded failed-fetch recovery and snapshot labelling, loaded only on a failed fetch
    legacy-compatibility.md        <- Pre-v5 records, loaded only for persisted history

  assistant-security/
    SKILL.md                       <- Tool descriptions and severity scale
    threat-model.md                <- STRIDE analysis
    code-review.md                 <- OWASP Top 10 review
    dependency-audit.md            <- Checks before a package is added; CVE dependency checking
    attack-surface.md              <- Attack surface mapping
    agent-authority.md             <- Agent/tool authority and durable context
    install-boundaries.md          <- Installer and filesystem ownership boundaries
    release-provenance.md          <- Dependency and release provenance
    workspace-trust.md             <- Unfamiliar repositories and tools, before anything runs
    prompts/threat-model.md        <- Deep analysis prompt pack

  assistant-advisory-triage/
    SKILL.md                       <- Advisory verdict, shipped-release proof, read-only authority
    evals/cases.json               <- Behaviour and activation eval cases

  assistant-review/
    SKILL.md                       <- Autonomous review/fix/re-review loop

  assistant-ui-qa/
    SKILL.md                       <- Exploratory UI QA: scope, runtime, exploration, report, safety
    references/issue-taxonomy.md   <- Severity, category, duplicate and coverage rules
    evals/cases.json               <- Offline behavior and activation fixtures

  assistant-docs/
    SKILL.md                       <- Mode selection and general protocol
    api-docs.md                    <- API surface documentation
    architecture.md                <- System overview generation
    readme-gen.md                  <- README generation from code analysis
    editing-checklist.md           <- Prose editing: meaning, terms and voice preserved
    changelog.md                   <- Release notes from git history
    migration.md                   <- Breaking change migration guides
    explainer.md                   <- Code explanations written into docs or comments

  assistant-skill-creator/
    SKILL.md                       <- Instruction-first skill authoring and assessment

  assistant-onboard/
    SKILL.md                       <- Scoped codebase orientation
    inventory.md                   <- Optional size/language inventory with local tools

  assistant-verification/
    SKILL.md                       <- Verification selection and evidence assessment
    references/                    <- Selection, evidence quality, lifecycle and methods
    evals/cases.json               <- Behaviour and activation eval cases

tools/
  skills/
    validate-skills.sh             <- Source validator for first-class skill metadata and contracts
    sync-operating-guidance.sh     <- Copies the shared rules from tools/progress into the skills
    check-instruction-block.py     <- Fails when the instruction block changed without a new version and notice
    sync-role-prompts.sh           <- Copies reconciled agent bodies into skills' references/roles/
    sync-plugin.py                 <- Builds plugins/assistant-framework/ and the marketplace files
  evals/
    run-skill-evals.sh             <- Provider-neutral per-skill eval fixture helper
    run-framework-instruction-evals.sh <- Provider-neutral framework instruction eval helper
    run-codex-framework-evals.sh   <- Opt-in paired Codex behavioral adapter

tests/
  test-p0-p4-contracts.sh          <- Framework contract and migration tests

```

## How it works

### For ideas (vague)
```
You: "I want to add caching to our API"
Workflow skill: Inspects existing behavior, resolves material choices, and plans the agreed outcome
```

### For tasks (concrete)
```
You: "Fix the null reference in UserService.GetById"
Workflow skill: Triages as Small, quick discovery, lightweight plan, fix + test + fresh independent review
```

### For TDD
```
You: "Use TDD to add a password strength validator"
TDD skill: Activates Red-Green-Refactor. Writes failing test first, implements minimum to pass, refactors, and reports each cycle.
```

### For thinking
```
You: "Think about whether we should use microservices or modular monolith"
Thinking skill: Loads perspectives.md, runs a perspectives debate with only the roles that can change the decision; if the choice is hard to undo, a fresh reviewer challenges the recommendation
```

### For research
```
You: "Research the best .NET caching libraries"
Research skill: Researches with primary sources, URL verification and explicit gaps
```

### For security
```
You: "Audit the auth flow for vulnerabilities"
Security skill: Loads code-review.md, runs OWASP Top 10 analysis
```

### For documentation
```
You: "Document the API"
Docs skill: Scans endpoints, extracts parameters/types, generates API reference with examples
```

### For new projects
```
You: "Learn this codebase"
Onboard skill: Maps structure, identifies patterns, and reports project orientation
```

### For brainstorming
```
You: "What are some ideas for improving the search experience?"
Thinking skill: Uses the constraints to compare useful alternatives; expands the search when requested
```

## Native skill routing

Each supported agent lists installed skills to the model from the required native
`name` and non-empty `description` fields. Claude Code normally shows both; Codex CLI
0.176.0 and later shows only names by default ([install notes](#install-from-the-marketplace)).
Body instructions apply after activation.
Skill instructions, relevant references, evaluations, project guidance, and
review provide the workflow discipline; there is no separate runtime router or
lifecycle enforcement layer. Ordinary skills start with concise instructions.
Contracts remain where persisted state, another agent, an explicit structured
response, or an executable validator consumes a defined format. A YAML rule
read by a model has the same instruction-following limits as prose.

Workflow metrics are optional, non-blocking observability.

SKILL.md frontmatter defines required native discovery fields and optional repository dependency metadata:

```yaml
---
name: my-skill
description: "..."
---
```

`name` and a non-empty `description` are required native discovery fields.
Repository skills may add optional `requires` only for validated hard
dependencies; omit it when none exist. Codex CLI 0.176.0 and later shows the model
only `name` by default; optional repository `requires` is not an activation signal.
Agents apply body instructions only after activation.
Top-level `effort` and `triggers` are retired and rejected by validation. Keep
representative activation examples in relevant references and positive/negative evals,
never in SKILL.md header metadata.

No runtime script changes are needed when adding a skill: add required discovery
fields, the two marker lines `<!-- always-on:start -->` and `<!-- always-on:end -->` near the top (the sync fills in the "Always" section), conditional `requires` when applicable, and focused evals. Then run
`tools/skills/sync-operating-guidance.sh --apply`, which fills in the shared rules, and `tools/skills/sync-plugin.py --apply`, and bump
`version.txt` so plugin users get the update.
Add contract files only for a named consumer or supported interface; validate
all supplied or explicitly referenced contracts. See the
[skill design guide](docs/skill-contract-design-guide.md).

### Trying the simplified skills

Test the skills on normal work and report the skill, source revision, request,
expected behavior, and actual behavior. Distinguish an inconvenient response
from a correctness, authority, or compatibility regression. Structural checks
and shorter instruction files do not establish better model results.

Plugin installs are cached per version, so updating the plugin replaces its
skill files; keep local edits in your own skills instead. Reverting a release
does not undo project work produced during testing.

## Design principles

- **Never guess** — Ask when ambiguous, state assumptions when clear
- **Right-sized ceremony** — Small tasks get lightweight treatment, large tasks get full workflow
- **Composable skills** — Each first-class `assistant-*` skill works standalone or together with the others
- **Progressive loading** — Each SKILL.md is small. Tool files load on demand.
- **Thinking tools are tools, not phases** — Use them when needed, not on every task
- **Evidence before change** — Current repository evidence, tests, and review gates guide delivery decisions
- **Covers weaknesses** — Documentation, diagrams, and onboarding compensate for developer blind spots


### Common guidance and unmatched activities

The rules that all skills share are written once, in `tools/progress/`. When a
rule is needed decides which file holds it, because Claude Code normally puts the
top of a skill back after it shortens a long conversation, but not the files a skill
opened:

| File | Holds | Where it goes |
|---|---|---|
| `always-on.md` | Rules for every step: approval first, the user's work, private data | Into every `SKILL.md`, near the top |
| `decision-stops.md` | How to ask for a decision, and what counts as approval | All 21 skills |
| `unattended-runs.md` | Rules for runs that nobody watches | All 21 skills |
| `request-alignment.md` | Answer every part of a request | docs, product-spec, research, review, workflow |
| `repeated-work.md` | When to stop after tries without progress | debugging, research, review, skill-creator, tdd, workflow |
| `wire-boundary.md` | Format of stored progress state | workflow |
| `operating-guidance.md` | Only says where the rules are now, for older setup texts and older copied agent files | All 21 skills |

Each skill has its own copies in `references/`, so a skill folder works on its
own, including inside the plugin cache. After editing the files in
`tools/progress/`, run `tools/skills/sync-operating-guidance.sh --apply`, then
`tools/skills/sync-plugin.py --apply`; the contract suites fail on drift. The
reasons are in [instruction placement](docs/specs/instruction-placement.md).

A run is unattended only when its setup says that nobody is watching the
session or will answer in it; otherwise every decision stop is asked in chat,
and the skill descriptions above describe chat. For an unattended run, copy this
text into its setup and fill it in:

```text
Nobody is watching this session or will answer in it.
Before anything else, load an Assistant Framework skill, such as
assistant-workflow, only to find its references/ folder; read
unattended-runs.md there and follow it. If that skill does not have the file,
try another skill of the framework. Do not start the skill's own process
unless the request matches it. Read the file again after a compaction or on
resume, before the next external write.
If you cannot open that file, take no irreversible step and make no external
write except one post: your question, or a short note that a decision is held,
saying that the Assistant Framework rules could not be opened. Post it on the
picked issue, or else the fallback place your instructions name, unless they
forbid posts. Post nothing when such a post is already open there, or when
only your own post started this run. When you cannot post, say it in your
output instead. A delegated worker returns it to its lead and posts nothing.
Keep secrets and private detail out of all of these, and stop.
A line below that is blank or still in <brackets> counts as missing.
Pick: <for example: issues with the label agent, or issues assigned to an account>
Owners, who approve irreversible actions: <account on each platform>
Write kinds: <for example: push to the work branch; open and update pull
requests; comment on the picked issue; change labels, status and fields>
Label, status and field changes: <exact changes, or which ones start nothing>
Spend cap: <amount>
Fallback place for posts: <place, or none>
Channels only the organization reads: <names, or none>
Team-only places: <names, or none>
Optional: <marker line; people whose answers count; extra targets; a plan>
```

[Unattended runs](tools/progress/unattended-runs.md#setup) explains each line.
An older copy of this text, which also names `operating-guidance.md`, still works.
A channel not named as read only inside the organization is treated as public.
For label, status and field changes, list that write kind, and name the exact
changes the run may make or say which of them start nothing, one by one or as a
group; the run asks about every other one. For ordinary triage that can read:
"Write kinds: comment; change labels, status and fields. Changes: add or remove
bug, docs and question; Severity, any value; close as duplicate." Moving a card
on a board, marking a pull request ready and requesting a reviewer are such
changes too. The label or assignment that picks the work is never changed, even
when you name it. The run also asks about any change it can see starting a CI
run, a deploy, a merge, a message to a customer or anything else beyond board
moves, changes to the item's own labels, status and fields, and ordinary change
notices, unless an owner approved it knowing that; no setup line turns that off,
except that posts to a channel you name as read only inside the organization are
ordinary notices. A bot command in a comment follows the same rule: list the
kind of change it makes as well, and naming it does not help when the run can
see it start anything more.
A missing item fails closed. When an owner applies the selecting label or
assignment, that approves the irreversible steps, and writes of kinds you did
not list, that the issue's title and body explicitly ask for, while the label or
assignment stays, unless an automation
account applied it or, on a public repository or a channel outsiders can
comment on, someone whose answers do not count opened the issue; then the run
prepares each such step, asks and pauses it. A label never approves running
code or a dependency from a fork, from someone else's later commits or named only
in the issue; only an owner's reply does. Automation that swaps the label when
work starts must keep it instead.

For requests no skill matches, the [optional instruction block](#optional-instruction-block)
carries short working rules: explain in plain English, follow a matching skill,
ask before risky or external actions, keep the user's files, put a decision
first when the work stops for one, and load the shipped rules for unattended
runs when nobody is watching.

Workflow v20 (plan schema 16.0) validates/migrates original v14/v15 authority, retaining
original and normalized digests, execution, actors, selected TDD and results. Review v12 and
five-lens research v5 use the same
[common task-level stagnation guard](tools/progress/repeated-work.md).
Research v5 needs five separate lens agents and a newly created peer reviewer;
historical v4 fallback records stay readable only.
Productive attempts and review/QA rounds have no cumulative ceiling, except that
two changes-only review rounds in a row with only should-fix points end a review. Historical
counters/labels remain evidence; missing progress history is an explicit gap.
No native/model pilot, reduced-friction, quality, time or cost improvement has
been established by structural checks alone.
