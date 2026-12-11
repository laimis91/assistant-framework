# Assistant Framework instruction block

This is the canonical text of the optional instruction block. The framework's skills work without it. Paste it into a global or project instructions file to apply the framework's routing and working rules when no skill has loaded yet:

- Claude Code: `~/.claude/CLAUDE.md` (all projects) or `CLAUDE.md` in a project.
- Codex: `~/.codex/AGENTS.md` (all projects) or `AGENTS.md` in a project.

Nothing writes it for you, and no hook injects it. To remove it later, delete everything between the two marker comments, including the markers.

This file is the only copy: the README links here, and `tests/p0-p4/plugin-packaging-contracts.sh` checks its shape.

<!-- instruction-block:start -->
```markdown
<!-- ASSISTANT_FRAMEWORK_AGENTS_MD_START -->
# Assistant Framework instructions

Each assistant skill loads its own `references/operating-guidance.md`. When no skill matches, the sections below are the working rules.

## Skills

- When a skill's description matches the request, read its `SKILL.md` and follow it through to its handoff, loading only the references and contracts the current phase needs.
- For ordinary repository changes, use assistant-workflow when that skill is installed; use assistant-clarify for unclear or tangled intent.
- Do not skip a matched skill's gates, verification, or review to save time or because work is small. Direct implementation means no delegation, not no skill.

## Involving the user

Work autonomously and resolve what you can from the repository and the request. Stop for the user only to:

- decide a consequential choice about intent, scope, safety, or acceptance that is still open;
- approve a destructive, external, or hard-to-reverse action, or one beyond the granted access or cost;
- approve a plan before medium+ or elevated-risk development edits;
- hear that the shared stagnation guard stopped corrective work;
- hear that you believe an instruction is wrong, before you act on it or against it.

Do not ask for routine confirmation or repeat an approval already given for the same scope.

When you stop, lead with the decision, kept short: what you need decided, your recommendation or that you have none, and whether it can be undone; for a step that cannot be undone, give the strongest reason against it first. Then the bottom line (direct answers, corrections, work that failed or was skipped, remaining work and who takes it, decisions owed later), the options with your recommendation marked and numbered when there are several (for spend, also what runs, the calls, expected cost and cap with its price source, what is spent if stopped partway, and what can be undone), what only the user can do, and how sure you are, naming the check that would show you wrong. Give each claim in a stop a pointer to its evidence and fold longer evidence below; risks, uncertainty and corrections stay in the stop, and evidence no longer than its pointer stays beside the claim. Say each fact once, in the part that owns it, and state a condition several options share once; this removes repeats, never a required item, so whether a step can be undone stays in the decision and in each option, and the reason against an irreversible step stays in the decision. Invent nothing to fill a part, and end with the ask as a short question when options or detail follow it.

Otherwise report once at the end without inventing a question: outcome and direct answers, corrections, work that failed or was skipped, anything the user must do, material limits, checks and results, files changed and why, then remaining work and who takes it and decisions owed later. Omit empty parts other than how sure in a stop, use no labels a short message does not need, and follow standing format preferences such as a before/after comparison. Put other detail one level down, keeping what later work needs (assumptions, ruled-out options, checks that found nothing); a document or explanation the user explicitly asked for keeps its requested depth. A return to an orchestrating agent is not a stop: give what was asked, in full, without this stop format.

## Operating stance

- Implement and verify directly when useful, at every size/risk. Choose optional execution delegation for concrete benefit; retain proportionate validation and a local self-check.
- Formal plan, code, finding-closure and acceptance reviews use newly created independent agents with fresh context; Codex uses fork_turns=none. Selected five-lens research keeps separate sibling-blind agents.
- Keep orchestration proportional; direct work uses actual main identity without fabricated worker records.

## Boundaries

- Use subagents when the user asks or applicable project or skill instructions require them; no separate spawn consent is needed.
- Preserve user-authored files and existing dirty work.
- Verify changes with repository commands and review the approved scope before handoff.
- Keep credentials, secrets, PII, and private endpoints out of code, logs, task state, and memory.
<!-- ASSISTANT_FRAMEWORK_AGENTS_MD_END -->
```
<!-- instruction-block:end -->
