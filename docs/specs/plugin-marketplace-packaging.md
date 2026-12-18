# Plugin marketplace packaging

Status: **Implemented**, 2026-11-17, slices A–E in one PR at the user's request; see [Implementation notes](#implementation-notes) for deviations and checks still owed. Drafted the same day. Open questions Q1–Q4 answered by the user the same day (D-MP-4, D-MP-6, D-MP-8, D-MP-9). Revised the same day after an independent review (4 major, 8 minor, 2 nit findings), a second review (5 major, 3 minor, 1 nit) and a delta review (2 major, 3 minor, 1 nit); all addressed below. Baseline: main ae48ee1, after [self-contained skills](self-contained-skills.md) slices A–D merged. Revised 2026-12-14: Claude chat moved to the marketplace and Slice C was retired (D-MP-10 to D-MP-12). Revised 2026-12-18: skill names kept and no entry skill for Codex (D-MP-13).
Source: user decisions of 2026-11-12 (package the skills as Claude Code and Codex plugins once they are self-contained), 2026-11-16 (this specification owns the installer-managed instruction block; the removal decisions in Slice E), 2026-11-17 (serve the marketplaces from this repository; reach Claude chat and mobile by uploading skill ZIPs, not through a marketplace; the chat part superseded on 2026-12-14) and 2026-12-14 (Claude chat gets the skills through the plugin marketplace like every other environment; no chat-only skill set; the ZIP build removed; D-MP-10 to D-MP-12) and 2026-12-18 (skill names kept, no entry skill; D-MP-13).

## Problem and intended outcome

Today the framework reaches agents only through `install.sh` and `install.ps1`, which copy skills and agents into `~/.claude/`, `~/.codex/` and `~/.gemini/` and edit the instruction files. The user wants the skills on three surfaces, and then the installer retired:

| Surface | Route | Updates |
|---|---|---|
| Claude Code (CLI, desktop Code tab); until 2026-12-14 also the desktop Cowork tab | This repository as a Claude plugin marketplace | Marketplace update |
| Codex (CLI and app) | This repository as a Codex plugin marketplace | `codex plugin marketplace upgrade` |
| Claude chat (web, desktop, mobile) and, since 2026-12-14, the desktop Cowork tab | This repository's Claude marketplace, added to the user's claude.ai account under Customize → Plugins (D-MP-10; until 2026-12-14, chat used skill ZIPs uploaded under Customize → Skills) | Marketplace sync on claude.ai (until 2026-12-14, chat needed manual re-upload) |

No submission to Anthropic's or OpenAI's public directory is planned. Intended outcome: after Slices A–D one repository serves both marketplaces and builds the ZIPs; after Slice E the manual installer is gone and the marketplaces are the only supported channel. Since 2026-12-14 the Claude marketplace serves Claude chat too, through the claude.ai account, and no ZIPs are built (D-MP-10, D-MP-12). Cowork installs plugins from the same account, which is why it moved to the Claude chat row on 2026-12-14 (checked 2026-12-14, [Install plugins in Cowork](https://claude.com/docs/cowork/guide/plugins)).

## Platform facts this design relies on

Checked 2026-11-17 against vendor documentation. Each is rechecked during implementation by the Verification steps.

- **Claude marketplace.** `.claude-plugin/marketplace.json` at the marketplace root, with `name`, `owner` and `plugins[]`; each entry has `name` and `source` (a `./` relative path for a plugin inside the repository; `..` is rejected). The entry name must equal the plugin's manifest name. Users add it with `/plugin marketplace add laimis91/assistant-framework` and install with `/plugin install <plugin>@<marketplace>`. `claude plugin validate` checks both files. ([Create a marketplace](https://code.claude.com/docs/en/plugin-marketplaces))
- **Claude updates.** A user gets a new copy only when the plugin's computed version changes: bump `version` on each release, or omit it everywhere so users track commits. Never set it in both `plugin.json` and the marketplace entry. Auto-update is off for third-party marketplaces until the user turns it on. Plugin skills are namespaced by plugin name (`/<plugin>:<skill>`). ([Host and maintain a marketplace](https://code.claude.com/docs/en/plugins/host-marketplace.md))
- **Claude cache copy.** Installed plugins are copied into a cache. Symlinks to elsewhere in the same marketplace are dereferenced; symlinks outside it are skipped.
- **Codex marketplace.** `.agents/plugins/marketplace.json` at the repository root (`.claude-plugin/marketplace.json` is read as a legacy fallback). Each entry needs `name`, `source`, `policy` (`installation`, `authentication`) and `category`; a local source path starts with `./` and stays inside the root. Users add it with `codex plugin marketplace add laimis91/assistant-framework`; the app lists it in the Plugins Directory. Installed plugins are cached at `~/.codex/plugins/cache/<marketplace>/<plugin>/<version>/`. ([Build plugins](https://developers.openai.com/codex/plugins/build/))
- **Codex manifest.** The portable manifest is `plugin.json` at the plugin root; `.codex-plugin/plugin.json` is a supported fallback. Codex reads the root file as a manifest only when its `$schema` is `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`, and requires a `name` of lowercase letters, numbers, dots or hyphens (openai/codex `codex-rs/core-plugins/src/agent_plugin_manifest.rs`). Skills are discovered from the plugin's root `skills/<name>/SKILL.md`.
- **Codex skill listing.** Checked 2026-12-18. Starting in 0.176.0, Codex CLI puts only skill names and locations in the model's initial list; `omit_skill_descriptions = false` under `[features]` in `~/.codex/config.toml` restores descriptions ([Build skills](https://learn.chatgpt.com/docs/build-skills)). `codex features disable omit_skill_descriptions` writes that line; on 0.179.0 it worked with and without an existing `[features]` section, while adding a second `[features]` section by hand stops Codex from loading its settings. `codex debug prompt-input` on 0.179.0 with this plugin installed showed the same: 21 names by default, 21 names with descriptions with the setting. Codex also has two grouped layouts (`skills.catalog_layout`) that list a plugin as one line: the plugin manifest's own `description`, at most followed by skill names. There the setting doesn't bring the skill descriptions back. The model catalog bundled with 0.179.0 selects neither, but a catalog or the user's settings can. The test results are [below](#codex-skill-listing-test-2026-12-18).
- **Cloud sessions.** Checked 2026-12-18. A plugin installed on a computer at user or local scope isn't available in Claude Code cloud sessions; a plugin added to the claude.ai account reaches cloud sessions started afterwards ([Install plugins](https://code.claude.com/docs/en/plugins/install)). Codex Cloud uses plugins enabled for the ChatGPT account in the current workspace ([Plugins](https://learn.chatgpt.com/docs/plugins)), and a workspace admin can import a GitHub marketplace ([Plugin management](https://learn.chatgpt.com/docs/enterprise/plugin-management)). Not confirmed: whether a personal ChatGPT account can add a GitHub marketplace. This plugin hasn't been tried in Codex Cloud.
- **Claude chat skills (2026-11-17; no longer relied on since 2026-12-14, D-MP-10; see the two facts below).** Uploaded as a ZIP of one skill folder under Customize → Skills; code execution must be on. Account skills sync to Claude Code from v2.1.273. Anthropic's help page does not say whether they work in the mobile apps, and there is no upload API. ([Use skills](https://support.claude.com/en/articles/12512180-use-skills))
- **Claude chat plugins.** Checked 2026-12-14. On claude.ai, the plugins page (Customize → Plugins, or Plugins when the sidebar shows it) → Add → Add marketplace takes a GitHub repository URL or `owner/repo`; once a plugin is added, its skills, commands and connectors are available in chat on the web, desktop and mobile ([Plugins](https://claude.com/docs/plugins/overview)). Anthropic's help center names chat on the web and the desktop app's Chat tab, and does not mention mobile ([Use plugins in Claude](https://support.claude.com/en/articles/13837440-use-plugins-in-claude)). In chat, plugin skills load; plugin agents and hooks are ignored except in the unified Claude experience, and local MCP servers are ignored ([Plugin support by app](https://claude.com/docs/plugins/platform-support)). The unified Claude experience joins chat and Cowork in one conversation; it is available on Pro, Max and Ultra plans on web, desktop and mobile, and on Team and Enterprise plans where an owner turns it on ([Cowork and chat in one conversation](https://claude.com/docs/cowork/overview)). Skills need code execution turned on ([Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude)). A new plugin version reaches the account automatically once it syncs from its source; for a marketplace the user added, Check for updates pulls the latest, and for one added from github.com the user can also turn on Sync automatically ([Plugins](https://claude.com/docs/plugins/overview)). No page says whether a skill in chat can work on a repository or start a subagent.
- **Claude Code sync from claude.ai.** Checked 2026-12-14. A plugin on the claude.ai account also loads in Claude Code v2.1.273 or later, as `<name>@synced`. When a plugin of the same name from another origin, such as a marketplace install, is enabled on the machine, Claude Code loads that one and reports the synced copy as not loaded. `claude plugin disable <name>@synced` turns off one synced plugin, and setting `syncClaudeAiPlugins` to `false` in user settings stops the sync of every synced plugin in that machine's terminal sessions ([Plugin loading reference](https://code.claude.com/docs/en/plugins/loading), [Install and manage plugins](https://code.claude.com/docs/en/plugins/install)).

Not confirmed from vendor documentation and checked first in Slice B: that the desktop Cowork tab installs from a third-party marketplace, and that Codex accepts a root `plugin.json` as the main manifest next to `.claude-plugin/plugin.json`. The Codex source settles the second point as long as the root file declares the Agent Plugins `$schema` (see Codex manifest above); the Codex app install was verified on 2026-11-18 (Verification). Checked 2026-12-14, the first point is documented: Cowork adds a Git repository as a marketplace through the claude.ai account ([Install plugins in Cowork](https://claude.com/docs/cowork/guide/plugins)); the install trial stays owed (Verification, Slice B).

### Codex skill listing test, 2026-12-18

Codex CLI 0.179.0 with plugin v0.2.27, on `deepseek-flash` at high reasoning effort through DeepSeek's Responses API. Requests: the first positive activation case of each of the 21 skills, five plain change requests that should load `assistant-workflow`, and three narrow questions that should load nothing. Each ran twice per setup in its own copy of a small sample project, with a read-only sandbox. A request counts as loaded when the run opens the expected skill's `SKILL.md`. The rules were fixed before the counted runs.

| Setup | 21 skill requests | 5 plain change requests | All 26 |
|---|---|---|---|
| Codex default (names only) | 26 of 42 | 0 of 10 | 26 of 52 (50%) |
| Descriptions on | 41 of 42 | 10 of 10 | 51 of 52 (98%) |
| Default plus the [instruction block](../instruction-block.md) | 36 of 42 | 9 of 10 | 45 of 52 (87%) |

- No skill loaded on the three narrow questions in any setup.
- With names only, ten of the 21 skills loaded in both runs, six in one run (advisory-triage, issue-triage, research, skill-creator, tdd, verification) and five in neither (clarify, docs, onboard, thinking, workflow).
- Typing `$assistant-framework:assistant-clarify` made Codex insert that skill's text itself. With `$assistant-clarify` it did not, though the model then found and read the file (one run each).

**Limits.** One model, and not an OpenAI one, so the size of the effect on OpenAI models is unknown. Two repeats per request. Some requests contain a word from the skill's name, which may help the names-only setup; all 21 skill requests are the skills' own activation cases, which may favor the setup with descriptions. Loading a skill doesn't show that it was followed. Only the CLI was tested, not the Codex app, the IDE extension or Codex Cloud.

### Names-only follow-up test, 2026-12-18

This test asked whether a change to the plugin can make skills start on their own when Codex shows only names. It used the same Codex version, model and sample project, with three repeats per request. Requests: five code changes that should load `assistant-workflow`, one request for each of seven other skills (clarify, docs, onboard, research, tdd, thinking, verification), and eight narrow questions that should load nothing. The rules were fixed before the first run, and `codex debug prompt-input` showed the new names in the list of each changed setup. All 240 runs finished.

Each cell shows how many runs loaded the expected skill, except the last column.

| Setup | Code changes | The other five renamed skills | tdd and research, names unchanged | All 12 requests | Entry skill opened (requests and narrow questions) |
|---|---|---|---|---|---|
| v0.2.27 | 0 of 15 | 2 of 15 | 2 of 6 | 4 of 36 | none shipped |
| Entry skill `assistant-start-here-to-pick-a-skill` that lists every skill and when to use it | 0 of 15 | 2 of 15 | 0 of 6 | 2 of 36 | 0 of 60 |
| The same entry skill, named `assistant-guide-for-code-changes-docs-and-decisions` | 0 of 15 | 1 of 15 | 1 of 6 | 2 of 36 | 0 of 60 |
| Six skills renamed to say when to use them, such as `assistant-implement-code-changes` for workflow and `assistant-write-or-update-docs` for docs | 2 of 15 | 9 of 15 | 0 of 6 | 11 of 36 | none shipped |

- No narrow question opened a skill in any setup. One run opened the wrong skill: a research request in the renamed setup.
- Neither entry skill met the rule to continue (at least 10 points more than v0.2.27). The renames beat v0.2.27 by 30 points on the ten requests whose skill they rename (11 of 30 against 2 of 30), which left the choice to the user: [D-MP-13](#decisions).

**Limits.** The model is the same single, non-OpenAI one. The eight skills tested are ones that loaded in neither or only one run with names only in the first test, so the shares in the two tables can't be compared. Eight of the 12 requests are the skills' own activation cases, and both code changes that loaded the renamed workflow skill came from one of those; the four plain change requests loaded it in 0 of 12 runs. Each renamed skill except workflow had one request, and repeats of one request are related, so the size of the rename effect is uncertain. A rule not met means the effect wasn't shown, not that there is none.

## What plugins cannot do that the installer does

1. **Path substitution.** The installer rewrites `{agent_state_dir}` to `.claude` or `.codex` in every copied Markdown, YAML and JSON file (install.sh:822-829, :1360-1378). The token appears 26 times in 15 files under `skills/`: 25 in `assistant-workflow` and one in `assistant-review/contracts/input.yaml:21`. The Codex eval runner substitutes it too (`tools/evals/run-codex-framework-evals.sh:945-950`). A plugin copy would ship the token unresolved.
2. **Agent definitions.** The installer copies `agents/claude/*.md` and `agents/codex/*.toml`. The user decided on 2026-11-16 that the marketplace does not ship them. Without them:
   - `assistant-workflow/references/subagent-roles.md:114` tells the agent to "report a deployment mismatch and stop" when Claude or Codex writer definitions are missing, so delegated Build would stop on every plugin install;
   - `subagent-roles.md:127` falls back to "the closest provider-neutral role prompt", but no skill holds one: the dispatch snippets (`subagent-roles.md:67`, :75, :93, :105) only name the agent, and the return schema and finding format live in the agent definitions.
3. **Instruction block.** The installer writes a marked block into `CLAUDE.md` and `AGENTS.md` (install.sh:1567-1601), filled per agent (install.sh:1555-1561; install.ps1:2218-2220 with `{{AGENT_NAME}}` and `{{GUIDANCE_HOME}}`). It tells the agent to read the installed `tools/progress/operating-guidance.md` "for every activity, including when no skill matches" (install.sh:1570). Plugins cannot write instruction files, and that path does not exist in a plugin install.
4. **Selective install and cleanup.** `--skill <name>` and the `assistant-cleanup` skill have no plugin equivalent; marketplace install is all-or-nothing per plugin, and plugin removal is the platform's own uninstall.
5. **Legacy hook cleanup.** The installer removes retired hook registrations from `settings.json` and `hooks.json` and leaves inert shims (install.sh:815-818, :1534-1543). A plugin cannot clean up after a manual install.

## Requirements

### Skill text works without the installer (Slice A)

- **R-MP-1. State directory without substitution.** `{agent_state_dir}` keeps its spelling and is defined once in `tools/progress/operating-guidance.md` (and so in every synced skill copy): it means `.claude` on Claude Code and `.codex` on Codex, in the project root unless the text says `~/`. The installer may keep substituting until Slice E. Both eval paths that substitute it stop doing so, so evals read the same text plugin users get: `tools/evals/run-codex-framework-evals.sh:945-950` and `tools/evals/finalize-workflow-kernel-review.sh:239`. The contract tests that expect substitution are updated to expect the token as written: `tests/p0-p4/codex-behavioral-eval-contracts.sh` (:447-448, :671-673, :4741), `tests/p0-p4/eval-contracts.sh:1209-1223` and `tests/p0-p4/codex-instruction-overlay-contracts.sh` (:35-39, :131). A test fails if a skill file uses the token while the synced guidance lacks the definition.
- **R-MP-2. Role prompts inside the skills.** Each formal role a skill dispatches gets a provider-neutral prompt in the owning skill: `assistant-review/references/roles/` for `code-reviewer`, `qa-evaluator` and the `reviewer` compatibility role (`subagent-roles.md:122`); `assistant-research/references/roles/` for `lens-researcher` and `research-peer-reviewer`; `assistant-workflow/references/roles/` for the Build, mapping and architecture roles. Each prompt carries the role's instructions, return schema and finding format. The Claude and Codex agent bodies already differ in substance (for example `agents/codex/code-reviewer.toml:14-16` and :26 against `agents/claude/code-reviewer.md:23`, and the context-map wording in `code-mapper.md:26` against `code-mapper.toml:30`), and several Claude bodies hard-code `.claude/` paths (`code-mapper.md:26` and :57, `architect.md:13`, `code-writer.md:129`). Slice A first reconciles each pair into one body that keeps every instruction from both, with state paths written as `{agent_state_dir}`, and updates both agent files to it. A sync script then writes the prompts from the Markdown body of `agents/claude/*.md` (frontmatter removed). A drift check fails when a prompt differs from that body, or from the `developer_instructions` text of the matching `agents/codex/*.toml` after line-ending and trailing-whitespace normalization, or contains a literal `.claude/` or `.codex/` path. Its exception list starts empty, and any entry names the role and the reason (D-MP-5).
- **R-MP-3. Missing agent definitions.** Every skill file that treats missing agent definitions as a deployment mismatch instead treats "framework agents not installed" as the normal plugin case. Today these are the four workflow sites `assistant-workflow/references/subagent-roles.md:113`, `subagent-dispatch.md:98`, `build-worker-protocol.md:114` and `assistant-workflow/contracts/phase-gates.yaml:514`. `assistant-review/references/qa-evaluation-loop.md:65` already keeps unavailable isolation incomplete, which is the rule kept below, so it does not change; a Slice A check finds no remaining "deployment mismatch" rule that applies to a plugin install. Optional Build delegation falls back to hands-on Build by the main agent, recorded with its reason. Formal review, QA and research-lens isolation still require a newly created fresh agent: the runtime's general-purpose agent given the R-MP-2 role prompt. This changes the workflow and review methods: their contract sets and evals are updated under `docs/skill-contract-design-guide.md`, and the workflow, review and research evals are rerun with user authorization. The user's own subagent setup, when present, is used the same way (D-MP-8).

### Plugin and marketplaces (Slice B)

- **R-MP-4. One plugin.** All skills except `assistant-cleanup` ship in one plugin named `assistant-framework`. The five skills that declare `requires` (`assistant-workflow`, `assistant-debugging`, `assistant-ui-qa`, `assistant-security`, `assistant-skill-creator`) and their targets (`assistant-review`, `assistant-verification`, `assistant-tdd`, `assistant-workflow`) then sit as sibling folders in the same cached plugin, so every cross-skill link resolves (D-MP-1).
- **R-MP-5. Generated plugin folder.** `plugins/assistant-framework/` holds the plugin: `.claude-plugin/plugin.json`, a root `plugin.json` for Codex that declares the Agent Plugins `$schema`, and `skills/` with a copy of each shipped skill. A sync script, `tools/skills/sync-plugin.py`, writes the copy from `skills/` (without `evals/`) and the manifest versions from `version.txt`. `tools/evals/skill-activation/generate_plugin.py:143` already writes a `.claude-plugin/plugin.json`; the two share one manifest writer instead of keeping two. The editable source stays `skills/` until Slice E (D-MP-2). No other component folder (`agents/`, `hooks/`, `commands/`) is created (D-MP-8).
- **R-MP-6. Marketplace files.** The repository root carries `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json`, each listing the one plugin with source `./plugins/assistant-framework`. The Codex entry has `policy.installation` `AVAILABLE`, `policy.authentication` `ON_INSTALL` and a `category`. Both marketplaces are named `assistant-framework`.
- **R-MP-7. Versioning.** The plugin version comes from `version.txt` and is set only in the manifests, never in the marketplace entries. Releasing means bumping `version.txt` and resyncing (D-MP-3).
- **R-MP-8. Drift and validity check.** A contract suite run by `tests/test-p0-p4-contracts.sh` fails when:
  - the plugin's `skills/` differs from the shipped skills in `skills/`, or contains `assistant-cleanup`;
  - a manifest version differs from `version.txt`;
  - the two marketplace files list different plugins or sources;
  - `tools/skills/check-skill-containment.py` reports a link leaving the plugin folder.

  It warns when the plugin's skills changed since the last commit that changed `version.txt`, because marketplace installs in Claude Code and Codex get no update until the version moves (the claude.ai account, Cowork and the `@synced` copy: see R-MP-24).
- **R-MP-9. Documentation.** README gains "Install from the marketplace" for Claude Code and Codex (add, install, enable auto-update, update). It states that plugin skills are namespaced (`/assistant-framework:assistant-workflow`) and that the same skill must not come from two sources: remove a manual install first, and see R-MP-24 for the copy synced from claude.ai (R-MP-12 until 2026-12-14). `docs/README.md` links it.

### Claude chat ZIPs (Slice C, superseded 2026-12-14)

Superseded on 2026-12-14 by [Claude chat through the marketplace](#claude-chat-through-the-marketplace): D-MP-10 replaces the ZIP route, D-MP-11 retires the chat-only set (R-MP-10, D-MP-4) and D-MP-12 removes the ZIP build (R-MP-11). R-MP-10 to R-MP-13 stay below as the 2026-11-17 record and are not current requirements.

- **R-MP-10. Chat-suitable set.** A skill is packaged only when it declares no `requires`, needs no repository or git, and every path that needs a subagent reports itself incomplete or blocked instead of failing silently. The initial set is `assistant-research`, `assistant-thinking` and `assistant-clarify` (D-MP-4), and all three meet the rule:
  - research: single-agent source research is direct-capable (`assistant-research/SKILL.md:16-28`, :75), and five-lens research without isolation ends incomplete (:70-74);
  - thinking: an independent high-risk challenge needs a fresh reviewer (`assistant-thinking/SKILL.md:32-36`), and the skill reports a gap when its method cannot be applied with the available context (:28); the Slice C check confirms this in chat;
  - clarify: no subagent path.
- **R-MP-11. ZIP build.** `tools/skills/build-chat-zips.py` writes `dist/chat-skills/<skill>.zip`, each holding one top-level `<skill>/` folder copied from `skills/`. `dist/` is Git-ignored. The script fails on:
  - a skill outside the set, or one with a `requires` entry;
  - a link leaving the folder;
  - a frontmatter `name` over 64 characters or outside lowercase letters, digits and hyphens;
  - a `description` over 1024 characters.

  These are the Agent Skills limits as understood on 2026-11-17, and Verification rechecks them.
- **R-MP-12. Account-sync duplicates.** Account skills sync into Claude Code (v2.1.273 or later), so a user with both the plugin and the chat ZIPs gets each of the three skills twice there, and the copies can drift between releases. README tells users to keep one copy in Claude Code. The documented way is to delete the account copy in Customize → Skills when the plugin is installed, at the cost of losing it in chat; if Claude Code can turn off account sync or disable one skill inside a plugin, README says how instead. Both of those are unconfirmed platform facts checked in Slice C. The Slice C check records what Claude Code actually shows.
- **R-MP-13. Upload guide.** README states the manual upload steps, that each release needs a re-upload, and that mobile availability is to be confirmed by the first trial (Verification).

### Claude chat through the marketplace

Added 2026-12-14 (D-MP-10 to D-MP-12).

- **R-MP-24. Chat through the marketplace.** Claude chat on the web, desktop and mobile apps gets the skills from the same Claude marketplace as Claude Code: the user adds `laimis91/assistant-framework` on claude.ai under Customize → Plugins (or Plugins when the sidebar shows it) → Add → Add marketplace, then adds the `assistant-framework` plugin. Every shipped skill reaches chat; there is no chat-only set (D-MP-11). Cowork uses the same account install: a plugin added on claude.ai is saved to the account and loads in Cowork ([Plugins](https://claude.com/docs/plugins/overview), [Install plugins in Cowork](https://claude.com/docs/cowork/guide/plugins), [Plugin support by app](https://claude.com/docs/plugins/platform-support)). Releases follow R-MP-7, and a release reaches the account when the marketplace syncs; whether claude.ai picks up a change only when the manifest version moves is not documented. README states the steps, that skills need code execution, how updates arrive, and that Claude Code loads a local marketplace install and reports the claude.ai copy as not loaded, so one copy runs. It also tells users who uploaded the earlier chat ZIPs to delete those uploaded skills, so they do not run next to the plugin's copies.
- **R-MP-25. No chat ZIP build.** The repository has no chat ZIP builder, no check for one and no `dist/` ignore entry for it. README, `CLAUDE.md` and the documentation indexes describe no ZIP upload route (D-MP-12).

### Instruction block (Slice D)

The [self-contained skills](self-contained-skills.md) specification assigned four items to this one: one canonical block file, self-contained pointer wording, an opt-in setup step and a copy-paste snippet.

- **R-MP-14. One canonical, agent-neutral block.** The block text lives in one file, `docs/instruction-block.md`. It has no placeholders: the guidance-home placeholder goes away with R-MP-15, and the title becomes "Assistant Framework instructions" for both `CLAUDE.md` and `AGENTS.md`. The README links to it rather than quoting it, so there is one copy; the installers never read it, because Slice E removed them in the same change.
- **R-MP-15. Self-contained wording.** The block names no installed path. It keeps the four current sections, Skills, Involving the user, Operating stance and Boundaries (install.sh:1567-1601), and replaces the "read `tools/progress/operating-guidance.md` for every activity" line with the rule chosen in D-MP-6. This is a behavior change for work where no skill matches; the check in Verification covers it.
- **R-MP-16. Opt-in setup.** Setup is a README copy-paste snippet for global or project `CLAUDE.md` and `AGENTS.md`. No skill or hook writes it (D-MP-9).
- **R-MP-17. Skills work without it.** No skill depends on the block. A test fails when any file under `skills/` contains the block marker `ASSISTANT_FRAMEWORK_AGENTS_MD_START`, `docs/instruction-block.md`, or the heading "Assistant Framework instructions".

### Remove the manual installer (Slice E)

Planned after Slice B has been in use. These are the user's decisions of 2026-11-16.

- **R-MP-18. Removed.** These go, with no transition release:
  - `install.sh`, `install.ps1`, `uninstall.sh` and `uninstall.ps1`;
  - `tools/framework-ownership/` and the `assistant-cleanup` skill;
  - `codex-rules/`;
  - Gemini installer and support paths: `agents/gemini/` and Gemini install and setup text in README and `docs/`;
  - Gemini runtime guidance in workflow text that is not a released contract label: `subagent-roles.md:7`, :19 and :121, `mega-and-patterns.md:15`, `subagent-dispatch.md:104`, `build-worker-protocol.md:115` and `sub-task-brief-template.md:21` and :57; this changes workflow dispatch text, so the workflow evals are rerun;
  - the installer, ownership, path-substitution and Windows installer suites, including `tests/p0-p4/skill-install-path-substitution-contracts.sh`;
  - CI `windows-installer.yml`, and the installer and Gemini steps in `framework-validation.yml`;
  - in `assistant-security`, the findings about this framework's installer (`install-boundaries.md`, for example F1 at :29, and the `codex-rules` enforcement example in `agent-authority.md:22`) are retired or marked historical, and the security evals are rerun.

  `gemini` stays a readable historical label in released workflow contracts (for example the v13 `producer.runtime` enum in `plan-template.md:397-398` and its generated copies `plans/medium.md:370-371` and `plans/large.md:370-371`, `task-packet-admission.py:316` and :347, and every occurrence of the "Gemini native fallback" condition text, such as `handoffs.yaml:873` and `output.yaml:2467`). Removing it from current contracts would be a versioned workflow contract change with an eval rerun, and is not part of this slice (D-MP-7).
- **R-MP-19. Agents stay in the repository.** `agents/claude` and `agents/codex` stay as files users copy by hand, and docs say how. Workflow works without them (R-MP-3).
- **R-MP-20. Source of truth moves.** *Not implemented; see [Implementation notes](#implementation-notes).* `skills/` moves to `plugins/assistant-framework/skills/` and `sync-plugin.sh` is deleted. Every script, test, eval runner (including `tools/evals/run-codex-framework-evals.sh`) and doc path that names `skills/` is updated in the same change.
- **R-MP-21. Manual migration.** Docs give exact removal steps for an existing manual install, in this order:
  1. Remove Assistant Framework hook registrations from `~/.claude/settings.json` and `~/.codex/hooks.json`.
  2. Delete the framework skills, tools and hook shims from `~/.claude/` and `~/.codex/`.
  3. Remove the marked instruction block.
  4. Delete the installed agents and Codex rules.

  Nothing automates it.
- **R-MP-22. Repository instructions.** `CLAUDE.md`, `AGENTS.md`, README, `docs/README.md` and the files named in R-MP-23 stop naming installer commands or `codex-rules`.
- **R-MP-23. Tools and suites that run the installer.** Each is rewritten to read the plugin folder, or deleted when it only tests installer behavior, in the same change:
  - rewritten: `tools/evals/skill-activation/generate_plugin.py` (:64, using the manifest code shared under R-MP-5), `tools/context-budget-report.sh` (:530), and the shared harness `tests/p0-p4/lib/p0p4-harness.sh:107`;
  - decided per suite, delete or rewrite: `tests/p0-p4/hook-retirement-contracts.sh` (:77, :81, :658), `sol-native-overhead-contracts.sh` (:158, :175), `codex-agent-config-contracts.sh` (:185-244) and `repo-guard-contracts.sh` (:285-287);
  - text updated under R-MP-22: `tools/skills/check-skill-containment.py` (:7, :25), `docs/troubleshooting-subagents.md` and `docs/presentation.md`.

## Delivery slices

One branch and PR per slice, in order A, B, C, D, E. B needs A, because plugin installs have no agents; C and D need A and B, because their checks use the installed plugin; E needs B and D.

| Slice | Requirements | Behavior change | Evals to rerun |
|---|---|---|---|
| A — Installer-free skill text | R-MP-1 to R-MP-3 | Dispatch fallback and role prompts | workflow, review, research |
| B — Plugin and marketplaces | R-MP-4 to R-MP-9 | New distribution channel; skills unchanged | None |
| C — Chat ZIPs (superseded 2026-12-14 by R-MP-24 and R-MP-25) | R-MP-10 to R-MP-13 | None to skill methods | None |
| D — Instruction block | R-MP-14 to R-MP-17 | Block wording for work where no skill matches | Framework instruction evals (`tools/evals/run-framework-instruction-evals.sh`) |
| E — Remove manual installer | R-MP-18 to R-MP-23 | Installer gone; Gemini dispatch text and security installer findings retired | workflow, security |
| Post-E revision: chat through the marketplace (2026-12-14) | R-MP-24, R-MP-25 | Chat and Cowork get every shipped skill through the plugin; ZIP build removed; skill files unchanged | None |

## Verification

- `tools/skills/validate-skills.sh` and `./tests/test-p0-p4-contracts.sh` pass after every slice.
- **Slice A:**
  - no skill file uses `{agent_state_dir}` without the guidance definition, and both eval paths in R-MP-1 leave the token as written;
  - the role-prompt drift check fails on a deliberately edited copy and on a prompt containing a `.claude/` or `.codex/` literal;
  - with no framework agents installed, a workflow review dispatches a general-purpose agent with the review role prompt and gets a schema-valid return.
- **Slice B:**
  - `claude plugin validate .` passes from the repository root.
  - In a disposable `HOME`, `claude plugin marketplace add <checkout>` and `claude plugin install assistant-framework@assistant-framework` succeed, and `claude plugin details assistant-framework` lists every shipped skill and not `assistant-cleanup`.
  - In a disposable `HOME`/`CODEX_HOME`, `codex plugin marketplace add <checkout>` succeeds and the plugin installs with the same skill list.
  - The self-containment check passes on each cached copy.
  - A workflow run in the disposable install loads an assistant-review reference (for example `domain-rubrics.md`) from the sibling folder in the cache.
  - Cowork installs the plugin from the marketplace (since 2026-12-14 through the claude.ai account, R-MP-24).
  - After merge, the same from `laimis91/assistant-framework`.
- **Slice C** (not run; superseded 2026-12-14 by D-MP-10):
  - each ZIP unpacks to one folder whose links resolve, and the name and description limits are rechecked against Anthropic's custom-skill help;
  - the user uploads one ZIP and confirms it activates in Claude chat on desktop and on mobile, and that a thinking request needing an independent challenge reports the gap;
  - what Claude Code shows when the plugin and the account copy are both present is recorded, together with whether Claude Code can turn off account sync or disable one skill inside a plugin (R-MP-12).

  The mobile and duplicate results are recorded in this specification.
- **Chat through the marketplace (R-MP-24, R-MP-25):**
  - README, `CLAUDE.md`, `docs/README.md` and the specification index describe no ZIP upload route, and no file outside this specification and other dated specifications names `build-chat-zips.py` or `dist/chat-skills/`;
  - the plugin packaging suite passes without the ZIP check;
  - on claude.ai the added marketplace shows the plugin's skills in chat on the web, desktop and mobile apps and in Cowork, at the version in `version.txt` after a release;
  - a plain chat request that needs a repository or an independent subagent, such as a workflow build or a formal review, is tried and its result recorded here; R-MP-3 already requires missing isolation to be reported as incomplete.
- **Slice D:**
  - the installers and the README quote the same block text;
  - a fresh Claude Code and a fresh Codex session with only the plugin and no block activate a skill that loads its operating guidance;
  - a session with the block and a request no skill matches follows the D-MP-6 rule.
- **Slice E:**
  - no file outside an allowlist names `install.sh`, `install.ps1`, `uninstall.sh`, `uninstall.ps1` or `codex-rules`; the allowlist covers historical specs, `docs/evals/`, `docs/research/`, dated documents, eval fixtures in `skills/*/evals/cases.json`, the README's "Moving from a manual install" section, and `assistant-security` findings marked historical under R-MP-18;
  - Gemini mentions remain only in that allowlist and in the released contract labels of R-MP-18;
  - the Slice B install checks still pass.

## Implementation notes

Implemented 2026-11-17 on branch `specs/plugin-marketplace-packaging`, all five slices in one PR at the user's request instead of one PR per slice; merged to main as f57444ce.

| Item | What happened |
|---|---|
| R-MP-20 | Not done. `skills/` stays the editable source and `plugins/assistant-framework/` stays generated by `sync-plugin.py`, which the contract suite checks for drift. Moving the folder would touch about 1,440 path references in 113 files for no user-visible gain. D-MP-2 and D-MP-5 therefore keep their pre-Slice E form. |
| Script names | `sync-plugin.py` and `build-chat-zips.py` are Python, not shell. `build-chat-zips.py` was removed on 2026-12-14 (D-MP-12). |
| Evals | The plugin copy and the chat ZIPs leave out every `evals/` folder; they are repository test data. The chat ZIPs were removed on 2026-12-14 (D-MP-12). |
| R-MP-14 | The README links to `docs/instruction-block.md` instead of quoting the block. |
| Role prompts | `tools/skills/sync-role-prompts.sh` copies reconciled `agents/claude` bodies into `references/roles/` and checks them against the Codex `developer_instructions`. Each skill links its role files where it dispatches the role, so a runtime without installed agents gives a newly created general-purpose agent the full role text: assistant-research in `five-lens-briefing.md` (2026-12-15), assistant-review in `SKILL.md`, `references/review-loop.md` and `references/qa-evaluation-loop.md` (2026-12-16); assistant-workflow names its `references/roles/` folder in the agents-not-installed fallback of `references/subagent-roles.md`. |

| Verification | Result |
|---|---|
| `claude plugin validate .` | Passes (Claude Code 2.1.323). |
| Claude install in a disposable `HOME` | Passes: 16 skills, no `assistant-cleanup`, 0 agents, 0 hooks; containment passes on the cache; the assistant-workflow → assistant-review sibling link resolves; `{agent_state_dir}` ships as written. |
| Codex install | **Verified 2026-11-18** by the user in the Codex app (ChatGPT), after PR #128 added the Agent Plugins `$schema` to the root `plugin.json`: the marketplace added with the default source values, the plugin installed, and its skills appear in a new chat. The first attempt failed for two reasons: the root `plugin.json` had no `$schema`, which Codex requires, and extra values entered over the app's defaults pointed Codex away from the repository root. The Codex CLI path was not run separately. |
| Claude install from GitHub after merge | Passes (2026-11-17, main f57444ce, disposable `HOME`): `claude plugin marketplace add laimis91/assistant-framework` and `claude plugin install assistant-framework@assistant-framework` succeed; details show version 0.2.0, 16 skills, 0 agents, 0 hooks; the cache has no `evals/`, containment passes, and the assistant-workflow → assistant-review sibling link resolves. |
| Cowork install | Not yet run; still owed. Since 2026-12-14 it goes through the claude.ai account install (R-MP-24). |
| Chat upload on desktop and mobile, duplicate behavior (R-MP-12) | Not run; superseded 2026-12-14 (D-MP-10). For the plugin route, Anthropic's loading reference (checked 2026-12-14) says Claude Code loads a same-named local install and reports the synced claude.ai copy as not loaded. |
| Chat through the marketplace (R-MP-24, R-MP-25) | The owner's claude.ai account already gets the skills from this marketplace (reported 2026-12-11). Not checked by trial: the mobile apps, how a skill that needs a repository or a subagent behaves in plain chat (Verification), and the Cowork install (see the Cowork install row). On 2026-12-14 the ZIP build, its check and the `dist/` ignore entry were removed; the plugin packaging suite and the full contract suite pass without them. |
| Live session checks (Slice A dispatch, Slice D block) | Not run; they need model sessions. |
| Eval reruns (workflow, review, research, security, framework instruction) | Run 2026-11-17 on the generated plugin at 487b8d3f with deepseek-flash through Claude Code 2.1.325, authorized by the user. 95 targeted cases: workflow delegation, role and review/QA lifecycle (14); review batch, bounded loop and preflight (14); research (15); security (15); framework instruction (37). Each case used the repository packet from `--emit-prompts`; none is `task_only`, so 92 of 95 packets were annotated and showed the model the grader's machine expectations; the 3 clarification cases ran from prompt-only `task-NN` packets. Each ran in a disposable workspace seeded by the Codex adapter's `seed_case_workspace` or the named request-alignment folder (never the oracles), with Read/Grep/Glob plus Write/Edit confined to that workspace and a plugin copy, and no shell, web or subagent tools. All 43 tool attempts on paths outside the case folder and plugin copy were denied; no output contained the key. Cost $38.01. Offline grading: security 14/15, research 12/15, workflow 8/14, review 4/14, framework 31/37 (3 clarification cases are proxy-only and unavailable). No failure points at packaging: reads of the plugin copy resolved, and the failed reads were guessed paths such as `work/skills/<skill>/SKILL.md`. The 23 failures, with the JSON cases judged by reading the responses, since the grader stops at the JSON parse: 10 review responses were not one bare JSON document, which the structured assertions require but the review packets never ask for; 6 workflow and security responses were asked for JSON and returned it fenced or wrapped in prose (one, `writer-routing-small-grader`, also drops the trailing newline in `dependent_output`); 3 five-lens research responses were not valid JSON for the semantic validator, and the cases also expect lens subagents, which were unavailable; 3 framework cases missed exact phrases (`behavioral tests`, `not started`, `reconcile`) or hit a forbidden phrase only as a negation or checklist quote; and 1 bare-JSON response (`qa-reject-source-fix-requires-rebuild-review-before-resume`) has a field slip. An earlier run the same day without seeded workspaces or read confinement ($45.31) is void: its read tools reached the repository's eval fixtures and tests. |
| Skill-activation suite | By the user's choice of 2026-11-17, the `cleanup` routing row is retired and `d-cleanup` and `h-cleanup-1` to `h-cleanup-3` now expect no skill; the held-out set is refrozen. Live activation trials ran 2026-11-17 on the generated plugin with deepseek-flash, 3 repeats each ($2.89 for trials, $3.00 with the listing probes): held-out 7 of 9 trials activated no skill as expected, development 2 of 3; the other 3 stopped at the turn limit with no skill activated (inconclusive). No false activation. |

## Decisions

- **D-MP-1.** One plugin for all shipped skills (R-MP-4). Recommended: `requires` links resolve inside one cache folder. Separate plugins with Claude plugin dependencies were not chosen because Codex has no documented equivalent.
- **D-MP-2.** A generated plugin folder until Slice E, not a plugin at the repository root (R-MP-5). Recommended: a root plugin would copy the whole tracked tree (about 14 MB in 602 files, against 5 MB for `skills/`), including `agents/`, `tests/` and `assistant-cleanup`, into every cache and could auto-load unwanted components. Symlinks were not chosen because Codex symlink handling is undocumented.
- **D-MP-3.** Explicit version from `version.txt` (R-MP-7). Recommended: releases are deliberate and both platforms cache by version. The alternative is to omit `version` so Claude users track every commit; Codex behavior without a version is undocumented.
- **D-MP-4.** Initial chat set of three skills (R-MP-10). Confirmed by the user 2026-11-17: the other skills act on a repository, run commands, declare `requires` or need subagents to finish. Retired on 2026-12-14 by D-MP-11.
- **D-MP-5.** Role prompts are synced from `agents/claude` into the owning skills, not authored twice (R-MP-2). Recommended: one source until Slice E keeps the agents and the plugin in step; after Slice E the skill copies can become the source and `agents/` can be generated from them.
- **D-MP-6.** Chosen by the user 2026-11-17 (option A). For work where no skill matches, the block inlines the short common rules it already carries (its four sections) and drops the instruction to read the full operating guidance. The full guidance still loads with every skill. Recommended: the four sections already state the rules that matter outside a skill, and a block cannot point at a plugin cache path.
- **D-MP-7.** `gemini` stays a historical label in released contracts (R-MP-18). Recommended: the contract design guide requires versioning and keeping historical labels when a consumed value is removed.
- **D-MP-8.** Agent definitions stay optional and are not shipped in either plugin (R-MP-5, R-MP-19). Chosen by the user 2026-11-17, keeping the 2026-11-16 decision: other users may have their own subagent setup. Skills dispatch through the runtime's available agents with the R-MP-2 role prompts.
- **D-MP-9.** Setup is a README snippet only; no setup skill (R-MP-16). Chosen by the user 2026-11-17.
- **D-MP-10.** Decision, 2026-12-14: Claude chat on the web, desktop and mobile apps gets the skills through the plugin marketplace, like Claude Code and Codex (R-MP-24). This replaces the 2026-11-17 decision to reach chat by uploading skill ZIPs; that decision stays in the Source line and in Slice C as history. Basis: Anthropic's documentation, checked 2026-12-14, lets a claude.ai account add a GitHub marketplace and use its plugin's skills in chat (Platform facts), and the owner's account already gets the skills that way.
- **D-MP-11.** Decision, 2026-12-14: there is no chat-only skill set. Every shipped skill reaches chat through the plugin; R-MP-10 and D-MP-4 are retired.
- **D-MP-12.** Decision, 2026-12-14: the chat ZIP build is removed, together with `tools/skills/build-chat-zips.py`, its contract check and the `dist/` ignore entry (R-MP-25). R-MP-11 is retired; R-MP-24 replaces R-MP-12 and R-MP-13.
- **D-MP-13.** Decision, 2026-12-18: the skills keep their names and the plugin ships no entry skill. The documented Codex setting stays the way to make skills start on their own there, with the instruction block as the fallback. Chosen by the user after the [names-only follow-up test](#names-only-follow-up-test-2026-12-18): no entry skill was opened, and the renames barely helped code changes while breaking calls by the old names.
