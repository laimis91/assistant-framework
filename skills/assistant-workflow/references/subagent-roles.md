# Subagent Role Definitions

Reference for dispatching subagents through the active runtime's agent mechanism. When the framework's custom agents are installed (`~/{agent_state_dir}/agents/`), dispatch by the configured agent name — each agent carries its own system prompt, tool restrictions, and provider-specific model settings when that runtime supports them.

## Model selection guidance

Use **capability tiers**, not provider-specific model names, when deciding which model a role should use. Different runtimes name models differently, and some may not support custom per-role model files.

| Tier | Use for | Selection rule |
|---|---|---|
| **Fast / economical** | Shallow mapping, file inventory, locating entry points | Cheapest/fastest model that can follow structured output reliably |
| **Balanced / standard** | Deep reading, build/test loops, noisy output summarization | Default strong coding model for day-to-day reasoning and tool use |
| **Strongest / deep reasoning** | Architecture, implementation, high-confidence review | Best available coding/reasoning model; spend tokens here when mistakes are expensive |

Provider examples are only examples, not requirements:

- Claude: fast ≈ Haiku, balanced ≈ Sonnet, strongest ≈ Opus.
- Codex/OpenAI: fast ≈ the configured lightweight coding model, balanced ≈ the default coding model, strongest ≈ the highest-reasoning coding model available in the environment.

If the runtime does not expose model overrides for subagents, keep the role separation and tool-access constraints; use the default model and include the tier as guidance in the dispatch prompt.

## Reviewer dispatch (review rounds)

Before you dispatch a Code Reviewer, Reviewer or QA Evaluator, load the
assistant-review skill unless its `SKILL.md` is already in your context. It sets
the scope, passes and rounds; its role prompts alone do not.

Start a newly created agent in the Code Reviewer role: by its configured name when
it is installed, otherwise with the role prompt named under
[Fallback](#fallback-agents-not-installed).

Follow the [review loop](../../assistant-review/references/review-loop.md) and
[review handoffs](../../assistant-review/contracts/handoffs.yaml) for discovery,
closure, additional-round evidence, and return fields.

## QA Evaluator dispatch (QA rounds)

Use QA Evaluator only after build/test evidence and Code Reviewer or Reviewer compatibility result exist. It evaluates acceptance, not general code defects.

Start a newly created agent in the QA Evaluator role: by its configured name when
it is installed, otherwise with the role prompt named under
[Fallback](#fallback-agents-not-installed). The
[review handoffs](../../assistant-review/contracts/handoffs.yaml) name the context
to pass and the return fields.

## Fallback: agents not installed

When no framework agent definitions are installed, the normal case for a plugin install, the main agent builds hands-on and records `framework agents not installed` as the reason; optional Build delegation never blocks on it. When framework definitions are installed, a partial install stays an error. For missing new Claude or Codex writer definitions, report a deployment mismatch and stop; never silently use a nearest generic worker. Explicit legacy `code-writer` requests and separately authorized bootstrap execution record their real runtime identity. For other supported provider fallbacks, use the nearest available built-in subagent type and choose by capability tier rather than by provider-specific model name:

| Role | Supported fallback role | Recommended tier |
|---|---|---|
| Code Mapper | `Explore` or nearest read-only explorer | Fast / economical |
| Explorer | `Explore` or nearest read-only explorer | Balanced / standard |
| Architect | `general-purpose` or nearest planning agent | Strongest / deep reasoning |
| Builder/Tester | `general-purpose` or nearest coding agent with shell/test access | Balanced / standard |
| Code Reviewer | `general-purpose` or nearest read-only reviewer | Strongest / deep reasoning |
| Reviewer compatibility | `general-purpose` or nearest read-only reviewer | Strongest / deep reasoning |
| QA Evaluator | `general-purpose` or nearest read-only evaluator | Strongest / deep reasoning |

When using fallback types, include the full role instructions in the dispatch prompt (the agent won't have a built-in system prompt for the role). Load the owning skill first, unless its `SKILL.md` is already in your context, then use the provider-neutral role prompt it ships: assistant-review's `references/roles/` for Code Reviewer, Reviewer compatibility and QA Evaluator; assistant-research's `references/roles/` for the research lens and peer roles; this skill's `references/roles/` for Code Mapper, Explorer, Architect, Builder/Tester and the writers. A user's own subagent setup may take the same role prompt. Formal review, QA and research-lens isolation still need a newly created fresh agent.

Writer selection is owned by the Orchestrator; load `subagent-dispatch.md#concrete-writer-selection` for the four actual-evidence conditions, intelligent default, provider mapping, stale evidence stop, and compatibility rules. CodeWriter remains a logical role; concrete names do not weaken its verification, TDD, status, partial-work or independent-review contract.
