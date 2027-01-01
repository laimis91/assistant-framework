# AGENTS.md

## Project goal

Accepted 2026-12-14 and amended 2026-12-17 in [docs/project-goal.md](docs/project-goal.md): code and other research and development work produced by AI should reach the level of a very experienced professional, so any person without that knowledge gets results of top quality and performance. The skills should also let AI work on its own, from a task taken from a source the project defines to a working, verified change delivered for review, without a person in between; an action that cannot be undone still needs a named owner's approval. The main users are the project owner and other developers. The skills should supply whatever expertise the person lacks, without the person having to say in advance how much that is, so the goal is written for any person. This is direction, not current capability (see the goal file's dated notes). In software it spans intent and specs, tasks and tickets, code, maintenance, support, monitoring and debugging. Beyond code it covers any area, such as UI, 3D, physical-object or PCB design, supported by research and evidence; work in those areas is not forced through the software lifecycle. The skills are used in Claude Code and Codex, locally and in the cloud, and in Claude chat, and the goal covers all of them. Improvements go into the skills whenever possible; only what skills cannot do falls back to local Claude Code and Codex (for example hooks or global instructions), as the last resort. Read the goal file before planning, prioritizing or designing framework work.

## Documentation maintenance

Start repository work at [docs/README.md](docs/README.md), then load the task guide, relevant [specification](docs/specs/README.md) and owning source. For features and relevant bug fixes, update affected durable specs and guides in the same change, or report why they remain accurate. Before handoff, check changed claims against source, verify changed links, and name the documentation updated. Index new durable documents with explicit status. Keep development plans, task journals and per-run evidence in local Git-ignored state; commit durable requirements under `docs/specs/`. Historical plans and proposals do not establish implemented behavior.

## Repository

Assistant Framework is a framework repository, not an application; it ships its skills as a plugin marketplace for Claude Code and Codex.

Root `skills/assistant-*` directories are the editable source of truth. See `README.md` for architecture. Subagent roles live in `agents/claude/*.md` and `agents/codex/*.toml`.

## Workflow

- The main agent may implement and verify directly at every size/risk; choose optional execution delegation for concrete benefit.
- Formal plan/code/closure/acceptance reviews use newly created independent agents with fresh context (Codex `fork_turns=none`); selected research lenses retain sibling-blind isolation.

- Keep behavior-driving skill prose, contracts, evals, tests, and documentation aligned.
- Before changing skills, read `docs/skill-contract-design-guide.md`, which holds detailed contract rules.
- Every rule a skill needs ships in the skill or in `tools/progress/`. A skill change never requires the user to edit an instruction file; `docs/instruction-block.md` may repeat a rule but is never the only place of a rule that a skill needs (R-MP-17). Which file a shared rule goes in: `docs/specs/instruction-placement.md`.
- Run focused checks first, then the aggregate verification appropriate to the changed surface.
- When proposing verification, identify the remaining acceptance claims, reusable evidence, and smallest checks needed.
- Read `tools/progress/always-on.md` for every activity, including when no skill matches, and read it again after a compaction. Before you stop for a decision, read `tools/progress/decision-stops.md`; when the same correction repeats, `tools/progress/repeated-work.md`; in a run that nobody watches, `tools/progress/unattended-runs.md`.

## Commands

```bash
# Skills
tools/skills/validate-skills.sh
tools/skills/sync-skill-contract-guide.sh --check # --apply after editing docs/skill-contract-design-guide.md
tools/skills/sync-operating-guidance.sh --check   # --apply after editing tools/progress/*.md
tools/skills/sync-role-prompts.sh --check         # --apply after editing agents/
python3 tools/skills/sync-plugin.py --check       # --apply after any skills/ change
python3 tools/skills/check-skill-containment.py
python3 tools/skills/check-instruction-block.py   # after editing docs/instruction-block.md

# Contract suites
./tests/test-p0-p4-contracts.sh
```

Add a contract check only when it fails for a defect a user or maintainer would notice (structure, safety, contract consistency, eval grading); do not add checks that only pin wording in a skill file (`docs/specs/contract-test-cleanup.md` R-TC-1). Do not weaken permission prompts or destructive-operation safeguards. Tests use descriptive names and Arrange-Act-Assert where applicable.
