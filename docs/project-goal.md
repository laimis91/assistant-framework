# Project goal

Status: **Accepted** by the project owner on 2026-12-14, and amended by the project owner on 2026-12-17 to add [working on its own](#working-on-its-own). It states where the framework is heading, not what it does today. Current behaviour lives in `skills/` and the [specification index](specs/README.md). Dated notes and repository notes record the repository's state or checked external facts on the date given; they are context, not part of the goal. Update a dated note or repository note when the state or external fact it records changes.

## Goal

Code and other research and development work produced by AI should reach the level of a very experienced professional, without the person directing it needing that knowledge. The framework's skills should carry the expertise and direct Claude and Codex the right way, so that any person can do research and development at that level and deliver projects of top quality and performance.

Audience: the main users are the project owner and other developers. The skills should supply whatever expertise the person lacks, without the person having to say in advance how much that is, so the goal is written for any person and the skills should not assume what the person already knows.

## What the skills must do for the person

- **Understand the request.** Some requests need research or investigation before they can be answered. Do that work, establish what the person wants, and judge whether the request is suitable.
- **Check the request and warn.** Verify, test or stress-test the request, and warn the person when the approach they chose is a poor one.
- **Name the risk of continuing.** Tell the person when open unknowns make it risky to go on.
- **Propose the better route, even one that goes back a step.** When a better solution exists, propose it, even when the work must first go back a step, such as refactoring before implementing.
- **Realign on new evidence.** When new evidence appears, review the documentation again from the beginning and bring all of it into line with the evidence.

Two of these behaviours, **Check the request and warn** and **Name the risk of continuing**, are examples of signs to look for that a person without the expertise is getting professional-level results. Repository note, 2026-12-14: these signs alone do not show that a result reached that level; such a claim needs a bounded, matched observation of the result ([design guide](skill-contract-design-guide.md#validation-and-evidence)).

## Working on its own

Added 2026-12-17. The skills should also let AI work on its own: take a task from a source the project defines, such as an issue that a trusted person labels or assigns, and carry it through to a working, verified change delivered for review, without a person in between. People work at the two ends: before the run they define the task, its source and what the run may do; afterwards they review what it delivered. During the run it decides what the request, the project and the evidence back, records each decision where the reviewer sees it, and asks only what it cannot decide; a question pauses only the work that depends on it, and the rest goes on. The behaviours in [What the skills must do for the person](#what-the-skills-must-do-for-the-person) still apply: their warnings and proposals reach the person through the delivered change and the questions the run posts. An action that cannot be undone still needs the approval of an owner the project names, given before the run or asked for during it.

Dated note, 2026-12-17 (v0.2.27): the [decision stop channels](specs/decision-stop-channels.md) specification defines unattended runs. Their setup names the cue that nobody is watching, how work is picked, the owners, the write kinds the run may use, a spend cap and a fallback place for questions. Such a run decides and records instead of stopping, asks in the picked issue, and is resumed by the platform's triggers. The rules are instructed, not enforced. The only behavioural evidence is dry runs of written cases; no unattended run has yet taken a real task from a tracker to a delivered change. Starting runs and noticing replies are left to the platform.

## Scope

| Axis | Covers |
|---|---|
| Software lifecycle | Intent and specification → tasks and tickets → code, including maintenance, support, monitoring, debugging and similar work |
| Areas | Any area. Code, UI design, 3D models, real physical objects, PCBs and similar things are examples |

Skills such as research and skill creation should support areas beyond code, so that their results rest on evidence and research. The software lifecycle row covers software work; work in areas beyond code is not forced through it.

Dated note, 2026-12-15 (v0.2.12): no skill designs 3D models, physical objects or PCBs. Around that design, `assistant-product-spec` asks requirement questions for physical products, 3D objects and circuit boards; `assistant-release` covers shipping a hardware (PCB) revision; and `assistant-issue-triage` and `assistant-incident` handle hardware field failures. UI design exists only as `assistant-workflow`'s Design phase for UI/UX work (mandatory in its static-site playbook) and `assistant-review`'s UI / Visual Design rubric, not as a skill of its own. Update this note when a skill made for an area beyond code ships. The [specification index](specs/README.md) and the specifications it links hold the current state, including which skills have run behaviour evals and live activation trials.

## Where the skills must work

The skills are used in Claude Code and Codex, both on a local computer and in the cloud, and in Claude chat; the goal covers all of them. Dated note, 2026-12-14: every shipped skill reaches Claude chat through the plugin marketplace. No Anthropic page checked on 2026-12-14 says whether a skill in chat can work on a repository or start a subagent, and no trial has checked it in plain chat, so a skill that needs either may not work fully there. The [packaging spec](specs/plugin-marketplace-packaging.md) records what has been checked.

- **Skills first.** Put each improvement into the skills whenever possible, so that it is ready for Claude Code and Codex to load, both locally and in the cloud, and for Claude chat.
- **Local fallback.** Only what skills cannot achieve may depend on local Claude Code and Codex, for example through hooks or global instructions. That is the last resort, used only once skills are ruled out.
- **Ready for the cloud.** Deliver the skills only through the plugin marketplace, locally and in the cloud. How a platform loads them is outside the framework's control; keep every skill ready to load in the cloud wherever the platform supports it.

Repository note, 2026-12-14: this matches decisions already in place: each skill works from its own folder plus the folders of the skills it `requires`, and no shipped `SessionStart` hook injects the instruction block ([self-contained skills](specs/self-contained-skills.md)). The [instruction block](instruction-block.md) is optional; since 2026-12-24 every rule a skill needs ships with the skills, and the block held only what applies before one loads; since 2027-01-01 it may repeat such rules as a second copy, never as the only one (D-MP-18 in [plugin packaging](specs/plugin-marketplace-packaging.md)). Claude Code's [cloud environments](https://code.claude.com/docs/en/cloud-environments) page (checked 2026-12-14) says a cloud session loads the repository's `CLAUDE.md` and `.claude/skills/` and skills enabled on claude.ai. A cloud session does not bring over the user's `~/.claude/CLAUDE.md`, user-level hooks, plugins enabled only in user settings, or, in an Anthropic-hosted environment, marketplaces declared in the repository's `.claude/settings.json`. It runs repository hooks only in a session with one repository; a cloud thread started inside a project runs none and may skip repository skills. The [plugin install](https://code.claude.com/docs/en/plugins/install#install-a-plugin) page (checked 2026-12-14) says a plugin reaches cloud sessions started after it is added to the user's claude.ai account, where a marketplace can be added. So in an Anthropic-hosted Claude Code cloud session the marketplace route in Ready for the cloud runs through that account, not through repository or local user settings. For Codex cloud, OpenAI's [plugins](https://learn.chatgpt.com/docs/plugins) and [cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments) pages (checked 2026-12-18) say it uses plugins enabled for the ChatGPT account in the current workspace and skills stored in the repository, not plugins or personal skills that exist only on the user's computer. Whether a personal account can add this marketplace is not confirmed, and no trial has run these skills in Codex cloud.

## Using this goal

- Before planning, prioritizing or designing framework work, check that it moves toward the goal and keeps to the rules in [Where the skills must work](#where-the-skills-must-work).
- When a request conflicts with the goal, tell the user before building it.
- Only the project owner changes the goal, and the change records its date. Keep the goal summaries in `CLAUDE.md` and `AGENTS.md` in step with this file.
- This file holds direction only. Requirements go in [specifications](specs/README.md); plans and task order stay in local ignored state.
