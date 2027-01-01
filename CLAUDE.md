# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

The shared rules for every activity in this repository, also after a compaction (their links under `references/` are the files of the same name in `tools/progress/`):

@tools/progress/always-on.md

Before you stop for a decision, read `tools/progress/decision-stops.md`; when the same correction repeats, `tools/progress/repeated-work.md`; in a run that nobody watches, `tools/progress/unattended-runs.md`.

## Project goal

Accepted 2026-12-14 and amended 2026-12-17 in [docs/project-goal.md](docs/project-goal.md): code and other research and development work produced by AI should reach the level of a very experienced professional, so any person without that knowledge gets results of top quality and performance. The skills should also let AI work on its own, from a task taken from a source the project defines to a working, verified change delivered for review, without a person in between; an action that cannot be undone still needs a named owner's approval. The main users are the project owner and other developers. The skills should supply whatever expertise the person lacks, without the person having to say in advance how much that is, so the goal is written for any person. This is direction, not current capability (see the goal file's dated notes). In software it spans intent and specs, tasks and tickets, code, maintenance, support, monitoring and debugging. Beyond code it covers any area, such as UI, 3D, physical-object or PCB design, supported by research and evidence; work in those areas is not forced through the software lifecycle. The skills are used in Claude Code and Codex, locally and in the cloud, and in Claude chat, and the goal covers all of them. Improvements go into the skills whenever possible; only what skills cannot do falls back to local Claude Code and Codex (for example hooks or global instructions), as the last resort. Read the goal file before planning, prioritizing or designing framework work.

## Documentation maintenance

Start repository work at [docs/README.md](docs/README.md), then load the task-specific guide, relevant [specification](docs/specs/README.md) and owning source. For features and relevant bug fixes, update affected durable specs and canonical guides in the same change, or report a concrete reason they remain accurate. Before handoff, check changed claims against source, verify changed links, and name the documentation updated. Add new durable documents to the owning index with explicit status. Keep development plans, task journals and per-run evidence in local Git-ignored state; commit durable requirements under `docs/specs/`. Historical plans and proposals do not establish implemented behavior.

## Project Overview

Assistant Framework v0.2.63 (see `version.txt`) — a personal AI assistant framework providing composable skills, agents, rules, and tools for Claude Code and Codex. This is a **framework repo**, not an application — it ships as a plugin marketplace (`.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`) serving the generated plugin in `plugins/assistant-framework/`.

Root `skills/assistant-*` directories are the editable source of truth. Keep behavior-driving skill prose, contracts, evals, tests, and documentation aligned.

## Build and Test Commands

### Validation

```bash
tools/skills/validate-skills.sh          # Skill frontmatter and structure
./tests/test-p0-p4-contracts.sh          # Contract suites
tools/skills/sync-skill-contract-guide.sh --apply # After editing docs/skill-contract-design-guide.md: resync its skill copy
tools/skills/sync-operating-guidance.sh --apply   # After editing tools/progress/*.md: resync skill copies
python3 tools/skills/check-instruction-block.py   # After editing docs/instruction-block.md: version, table and README notice agree
python3 tools/skills/check-skill-containment.py   # Skill folders stay self-contained
tools/skills/sync-role-prompts.sh --apply         # After editing agents/: resync skills' references/roles/
python3 tools/skills/sync-plugin.py --apply       # After any skills/ change: regenerate the plugin
```

### Packaging

`skills/` stays the source of truth; never edit `plugins/assistant-framework/` by hand. Bump `version.txt` when shipped skills change, or plugin users get no update. See [docs/specs/plugin-marketplace-packaging.md](docs/specs/plugin-marketplace-packaging.md).

## Architecture

### Two-layer design

1. **Skills** (`skills/`) — Markdown-based prompt modules. Each skill has a `SKILL.md` entry point with required YAML frontmatter (`name` and `description`) and optional repository `requires` for validated hard dependencies. Sub-files load on demand (progressive loading). Skills are agent-agnostic.

2. **Tools** (`tools/`) — Script utilities used for repository validation, plugin generation and evals. Skills do not need them at run time, apart from the optional pattern library in a checkout.
   - `progress/` — The rules that skills share, one file per time of use; the sync script puts `always-on.md` into every `SKILL.md` and copies the other files to the skills on its list.
   - `skills/` — Skill validator and contract-guide/workflow-reference sync scripts.
   - `evals/` — Skill and framework instruction eval runners.
   - `patterns/` — Pattern library script.

Each supported agent discovers installed skills natively, then follows body instructions after activation. Claude Code normally shows the model each skill's name and description; Codex CLI 0.176.0 and later shows only names by default. Use `requires` only for validated hard dependencies. Keep representative activation examples only in contracts and positive/negative evals; top-level `effort` and `triggers` metadata are retired and rejected by validation.

### Agent configurations

`agents/` contains agent-specific definitions (architect, builder-tester, code-mapper, code-reviewer, explorer, intelligent-writer, mechanical-writer, qa-evaluator, lens-researcher, research-peer-reviewer, plus the compatibility `reviewer` and deprecated `code-writer` roles) for multi-agent orchestration. Claude agents are markdown files (`agents/claude/*.md`), Codex agents are TOML files (`agents/codex/*.toml`). These define subagent roles, tool access, and prompts. The plugin does not ship them; skills carry the role prompts in `references/roles/` (synced by `tools/skills/sync-role-prompts.sh`) so a fresh general-purpose agent can take a role.

Do not weaken permission prompts or destructive-operation safeguards.

## Mandatory: Skill Contract Design Guide

When creating or modifying skills, you **must** follow the contract design guide at `docs/skill-contract-design-guide.md`. Read it before starting any skill work: it holds the field, gate and handoff formats and every contract rule. Two rules to know before you open it:

- **Critical rules first in long skills.** In a `SKILL.md` over 8,000 bytes, the main approval, safety, privacy and reference-loading rules come before byte 8,000, frontmatter included, and a line under the title names the file's last line. This is about order, not length (R-MP-26).
- **Rules ship with the skill.** Every rule a skill needs lives in the skill or in `tools/progress/`; a skill change never requires the user to edit an instruction file, and `docs/instruction-block.md` may repeat a rule but is never the only place of a rule that a skill needs (R-MP-17). A rule for every step goes in `always-on.md`, a rule for one step in the file for that step (R-IP-1 to R-IP-3 in `docs/specs/instruction-placement.md`).

## Key conventions

- **Skills are markdown, not code.** They are prompt engineering artifacts. Edit them as structured prose, not programs.
- **Native skill discovery drives routing.** Adding a new skill requires only a well-described SKILL.md with the two always-on marker lines near its top (`sync-operating-guidance.sh --apply` fills them) and any actual consumed contracts; no runtime script changes are needed.
- **sync-plugin.py auto-discovers skills** — any subdirectory of `skills/` containing a SKILL.md ships in the plugin.
- **Contracts** (`contracts/` dirs) define structured input/output schemas in YAML. Instruction-only skills are valid; see the canonical guide.
- **Contract checks test behavior, not wording.** Add a check under `tests/p0-p4/` only when it fails for a defect a user or maintainer would notice (structure, safety, contract consistency, eval grading); a check that only pins a sentence in a skill file is not added. See `docs/specs/contract-test-cleanup.md` R-TC-1.
- **Tests** use descriptive names and Arrange-Act-Assert where applicable.
