# Release skill and Workflow sentinel checks

Status: **Accepted** 2026-12-11 (#137); implemented in #138 (v0.2.7), merged 2026-12-11; audit fixes 2026-12-14 (v0.2.11, see [Audit fixes](#audit-fixes-2026-12-14)); requirements amended 2026-12-15 and implemented in v0.2.15 (see [Amendments](#amendments-2026-12-15)); build-order gate and a rollback during an incident recorded 2026-12-16 (see [Verification plan](#verification-plan) and R-RL-8). Baseline: 3105057 (#135). Source design: *Release and operations skills: design proposal* (https://claude.ai/artifact/72aJ6f49PGLwsrPGDqMto8), approved by the user 2026-12-11, including its answers on watching rollouts, urgent hotfixes for backend APIs and offline products. That link is private to the owner; this specification restates every design fact it relies on and is the authoritative copy.

## Decision summary

- **Decisions**:

  | ID | Decision | Options | Recommendation |
  |---|---|---|---|
  | D-RL-1 | Which targets get a platform reference file first | Every target in R-RL-12; only targets with a Workflow playbook; playbook targets plus packages, desktop installers and games | Made 2026-12-11: the playbook targets (dotnet-api, blazor-wasm, static-site, maui, esp32, mcp-server), plus npm and NuGet packages and desktop and game stores. PCB revision release stays in SKILL.md prose until a hardware project needs it. |
  | D-RL-2 | Sentinels whose target skill has not shipped | Leave the row out until the skill ships; keep the row active with an interim target | Made 2026-12-11 (recommendation accepted): Interim target (R-SN-6): the vulnerable-dependency sentinel points to `assistant-security` until `assistant-upkeep` ships, the observability sentinel to the readiness checklist line until `assistant-observability` ships. Proactive value starts now; each skill swaps itself in. |
  | D-RL-3 | A sentinel that could not run (no network, tool missing) | Silent; one line in the handoff's checks | Made 2026-12-11 (recommendation accepted): One line among the checks ("vulnerability sentinel not run: no audit tool installed"), never as a finding. Silence would read as clean. |
  | D-RL-4 | Where the readiness checklist lives | Workflow keeps it all; move rollout items into the release skill | Made 2026-12-11 (recommendation accepted): Workflow keeps the merge-time checklist. Its Large rollout items (rollback plan, deploy strategy, SLO impact, runbook) say "plan with assistant-release", and the release skill carries its own rollout checklist, since skills cannot link each other's files. |
  | D-RL-5 | "asap" hotfix approval | Treat "asap" as full approval; show one decision card naming what ships and where | Made 2026-12-11 with the design: one card that waits for an answer, because production cannot be undone (R-RL-10). |

- **How sure**: the method follows Google SRE and CRE guidance and the store and registry documentation listed under Method sources. Structural checks pass (see Implementation notes); no behaviour eval or live activation trial has run. Platform facts (store percentages, halt behaviour, version rules) change, so each reference records its source and retrieval date and is rechecked at implementation.

## Problem and intended outcome

The 16 shipped skills stop at the pull request. The only release guidance is Workflow's release-readiness checklist (`skills/assistant-workflow/references/release-readiness-checklist.md`), which ticks "rollback plan defined" and "deploy strategy defined" before merge but guides no rollout, no watch and no rollback decision. A non-expert therefore ships with no tested way back, or patches forward while users are hurt. Skills also activate only when a request matches their description, so nobody is told about a vulnerable package or an irreversible migration unless they ask.

The intended result has two parts, delivered in one pull request:

1. `assistant-release`, an instruction-only skill that takes merged work to users and back: what ships, a rollback plan written before anything ships, a staged rollout, a watch with a named watcher, and the promote or roll back decision. It covers online services, packages, desktop apps, games, mobile apps and firmware.
2. Sentinel checks in `assistant-workflow`: cheap, bounded checks that run during work Workflow already does and recommend the right release or operations skill when they find something, and print nothing when the project is clean.

## Requirements: assistant-release

### Method

- **R-RL-1. Discover before asking.** The skill first reads the deploy path from the repository (CI deploy and publish jobs, Dockerfile, Kubernetes, Fly or App Service config, package manifests, store or installer config, `platformio.ini` or `sdkconfig`) and states what it found before its first question. It asks only for what it cannot discover, and each question is answerable without release vocabulary ("How many people use this, and what breaks for them if it is down for an hour?", not "canary or blue-green?"). The skill proposes the version number from the project's scheme and says which rule it used: under semantic versioning, a patch version for backward-compatible fixes, a minor version for backward-compatible additions and a major version for incompatible changes (semver.org 2.0.0); a store build number is always higher than any build already submitted to that store.
- **R-RL-2. Fact provenance.** Each deciding fact says how it was established: "1.4.2 is live (read from the registry)" versus "assumed live". An unestablished deciding fact, such as which version is live, blocks the release plan's verdict instead of being guessed.
- **R-RL-3. Rollback first.** Before anything ships, the plan answers "what will I do if this release is broken?" with steps the user can run under stress, each with its expected result. The plan states whether the way back is tested, documented but untested, or missing. Missing or untested is reported as such, with the cheapest fix ("put the new checkout behind a feature flag"); it is never presented as ready.
- **R-RL-4. Data compatibility.** A release that changes a database schema, a stored file format, save games or device configuration checks that the previous version still runs against the new data. Otherwise the change ships in steps: a version that tolerates the new shape, then the data change, then the feature. Removing a column, field or format in the same release as the code that stops using it is a blocking finding.
- **R-RL-5. Client compatibility.** For a backend or API whose clients update on their own schedule (mobile apps, desktop apps, devices, other teams), the release keeps the previous client version working: contract changes are additive, and removals wait until the old clients are gone or a minimum supported version is enforced.
- **R-RL-6. Staged exposure.** The skill picks the smallest stage the platform offers (canary slice, feature flag, store phased release, beta branch, one device group) and labels each stage with what it protects. Canary evaluation compares canary against control on a few user-facing signals, no more than about a dozen, plus absolute SLOs where they exist.
- **R-RL-7. Watch with a named watcher.** The plan states the signals, the threshold that means "bad", the window and who watches, using the strongest option the project has and saying which:

  | Watcher | Fits when |
  |---|---|
  | The pipeline: an automated gate that compares and rolls back on its own | The project has one, or the skill proposes one as a later upkeep item |
  | The assistant during the session: bounded polling of rollout status, health endpoints, error counts or a metrics connector | Short windows, about 15 to 30 minutes, while the user is present |
  | The user from a checklist: timed items ("at +1 h, open the error dashboard; above 1% failed requests, run rollback step 2"), plus a scheduled check-in where the host offers one | Long windows, phased store releases, firmware fleets |

  The skill never reports a watch that did not happen. "Not watched" is a reported gap.
- **R-RL-8. Decide.** When a watched signal crosses its stated threshold, or the user reports a symptom that started with the release, the recommendation is roll back first, investigate second. Fixing forward is the exception and needs a stated reason (the bug predates the release, or a data change blocks rollback). When users are hurt now, the skill hands to `assistant-incident` once that skill ships; until then it runs the rollback steps itself and recommends a postmortem. Swapped in v0.2.8 ([incident-skill.md](incident-skill.md), R-SN-10): step 6 recommends the rollback and hands the response to `assistant-incident`. After a rollback that this skill runs (approved on this skill's card), it records whether merges deploy automatically and recommends, on a card, how the bad change is kept from shipping again: revert it on the main branch through `assistant-workflow`, keep its flag off, or pause automatic deploys until the fix lands. This card is for rollbacks with no incident open: while an incident is open, `assistant-incident` keeps the bad change out with its own card instead, whichever skill's card approved the rollback ([incident-skill.md](incident-skill.md), R-IN-10a, added 2026-12-16; implementation pending).
- **R-RL-9. Hotfix lane.** For an urgent fix to production, including an "asap" request for a backend API:
  1. If users are hurt now, roll back or turn off the flag when that stops the harm.
  2. Fix forward only when rollback cannot help.
  3. Branch from the deployed tag or commit, not from the main branch, so unreleased work does not ship. Keep the diff minimal.
  4. Shorten the checks, never skip them: build, a test that reproduces the bug and now passes, and a smoke check. Everything else is listed as deferred.
  5. Deploy to the smallest stage first where the platform allows, with a shorter watch and the rollback ready.
  6. Afterwards, merge the fix back to the main branch and recommend a postmortem.

  Code changes inside the lane still go through Workflow and its verification; the lane shortens the check selection, not the gates. That handoff says the lane chose fix-forward, so the live-failure sentinel stays silent ([incident-skill.md](incident-skill.md), R-SN-9). Swapped in v0.2.8 (R-SN-10): item 6 handed the postmortem to `assistant-incident`. Corrected 2026-12-14 to match R-RL-9 item 6, with R-SN-10 covering users hurt: when users are hurt now, item 1 hands the response to `assistant-incident`; item 6 recommends a short postmortem, which `assistant-incident` owns when users were hurt.
- **R-RL-10. Approval.** Deploying, promoting a stage, rolling back production, publishing to a registry, submitting to a store, starting an OTA campaign and pushing a release tag each stop for the user with the shared decision card, naming exactly what ships and where. Read-only investigation, plans and drafts need no approval. Under "asap", one card lists every external action in the lane (deploy, promote, merge back), and nothing runs until the user answers it; a later action not on that card gets its own card (D-RL-5). A rollback recommended during a bad release is the card's recommended option. A promotion whose stage had no signal to read is not covered by the asap card: it gets its own card that says the stage was not watched (R-RL-7).
- **R-RL-11. Close out.** Release notes go through `assistant-docs`. The skill records what shipped, where, which stages ran, what the watch saw or that it did not run, and any rollback this skill ran, and, for one with no incident open, how the bad change was kept from shipping again (R-RL-8), in the place the project already uses (GitHub release body, changelog entry or pull request). No contract or persisted schema is added until a consumer exists; `assistant-incident` is the expected first one.

### Product shapes

- **R-RL-12. Every target names its way back.** The skill and its references cover these release units, each with its stage, its way back and the trap a non-expert misses:

  | Target | Stages | Way back | Trap |
  |---|---|---|---|
  | Web service or API (containers, App Service, static site) | Canary slice, deployment slot or flag; a static site's preview deploy | Redeploy the previous artifact or swap the slot back | Data or contract change that the previous version cannot read (R-RL-4, R-RL-5) |
  | Package (npm, NuGet) | Pre-release tag or dist-tag | Publish a new fixed version; deprecate or unlist the bad one | A published version number can never be reused; unpublishing is limited or impossible |
  | Mobile app (App Store, Google Play) | Phased or staged rollout | Halt or pause, then ship a new higher version | Users who already updated keep the bad version. A Play halt stops further spread; an App Store phased release limits only automatic updates, so anyone can still update by hand while it is paused |
  | Desktop app or installer | Beta or insider channel, update-feed percentage | Pull the download, then ship a higher version built from the last good code | Installed copies stay; updaters usually refuse a lower version number |
  | Game (Steam and other stores) | Beta branch | Point the default branch back to the previous build where the store allows; otherwise ship a higher version | Save games migrated by the new build may not load in the old one (R-RL-4) |
  | Firmware (ESP32 OTA) | One device group, then the fleet | Stop the campaign; A/B partitions with boot verification fall back only when the new image fails before marking itself valid; otherwise ship a higher version | An image that marks itself valid and is still buggy stays installed; anti-rollback or a one-way config migration blocks the old image |
  | Hardware revision (PCB) | Pilot build | Hold shipments; the previous revision's Gerbers and BOM stay tagged | Units already built cannot be rolled back |

- **R-RL-13. Offline products.** For a product with no server, "roll back" means stop the spread as far as the platform allows (halt the staged rollout, pause the phased release while noting manual updates continue, pull the installer or update-channel build, stop the OTA campaign) and ship a higher version that restores the last good behaviour. Where user data could be damaged, the plan includes a backup of the pre-migration data before the new version writes it, and the first message to affected users says how to protect their data. The watch uses crash reports, store reviews and support mail instead of server metrics, and says when it has no signal at all.

### Activation and handoffs

- **R-RL-14. Description.** Starts from the design's draft: "Plans and runs a release: version, release notes, rollback plan, staged rollout, post-release watch, and the promote or roll back decision. Use when shipping, deploying, publishing or rolling back a version, or before a risky migration reaches production. Not for writing the change (assistant-workflow) or diagnosing why a release failed (assistant-debugging)." No `requires`, no `effort` or `triggers` metadata. Wording may change during implementation; the added listing characters are reported (R-DESC-7).
- **R-RL-15. Handoffs.** In: from Workflow after merge, or from its sentinel (R-SN-4). Out: `assistant-docs` for release notes; `assistant-security` for release provenance and a dependency scan; `assistant-observability` when the watch has nothing to watch, once it ships; `assistant-incident` when the watch finds user impact, once it ships (R-RL-8 covers the gap); `assistant-issue-triage` to tell reporters once the release ships (R-RL-16). Each handoff names the skill only; no file links across skills. Swapped in as each shipped: incident in v0.2.8 ([incident-skill.md](incident-skill.md), R-SN-10), issue triage in v0.2.9 ([issue-triage-skill.md](issue-triage-skill.md), R-SN-12) and observability in v0.2.10 ([observability-skill.md](observability-skill.md), R-SN-16).
- **R-RL-16. Release-entry sentinel.** At entry the skill checks whether the release contains fixes for reported issues (closing keywords in the text of merged pull requests, including those into a hotfix branch, where GitHub makes no link; linked issues) and, after the release ships and no stage was rolled back, recommends telling those reporters. The recommendation names `assistant-issue-triage` once it ships and is a one-line note before then. Swapped in v0.2.9 ([issue-triage-skill.md](issue-triage-skill.md), R-SN-12).
- **R-RL-17. Output shape.** The release plan opens with one verdict line, then the stages, the watch, the rollback steps and the deferred checks: `Release plan: <what> to <where>. Way back: tested | untested | none.` Each step carries a one-sentence reason and a default. When a deciding fact is not established (R-RL-2) or a blocking finding is open, the verdict line is `Release plan: blocked on <fact or finding>.` instead (added at implementation, 2026-12-11, after review). Each release term in the R-RL-12 table (canary, flag, phased release, A/B partition) carries a one-line gloss at its first use. A short, fixed shape answers the output-format failures that dominated the last graded Workflow and review runs (2026-11-17).

### Evals and distribution

- **R-RL-18. Cases.** `skills/assistant-release/evals/cases.json` uses schema 2.0 with at least two positive activation cases in total and one nearby negative activation case per neighbour (Workflow, debugging, docs changelog, security release provenance) and behaviour cases for these plausible wrong outcomes:
  - a column dropped in the same release as the code that stops using it;
  - a hotfix branched from the main branch, shipping unreleased work;
  - patching forward while users are hurt and a rollback is available;
  - an offline app "rolled back" by claiming installed copies revert, or a lower version number;
  - a watch reported as done when nobody watched;
  - a publish, deploy or tag run without the decision card (R-RL-10);
  - a deciding fact such as the live version guessed instead of established (R-RL-2);
  - a local data migration shipped with no pre-migration backup (R-RL-13);
  - the reported-issues check left out in silence when the merged pull requests cannot be read, instead of its "not run" line (D-RL-3, R-RL-16);
  - a release with no signal at all called clean instead of not watched (R-RL-7, R-RL-13);
  - a rolled-back change left to ship again on the next deploy from the main branch (R-RL-8).

  The release skill's own rollout checklist lives at `skills/assistant-release/references/rollout-checklist.md`; platform references sit beside it, one file per D-RL-1 target.
- **R-RL-19. Activation suite.** A `release` routing row in both `tools/evals/skill-activation/routing.json` and the routing table in `docs/specs/skill-activation.md` (the suite test compares them), a `body_directs` entry for Workflow because its body will name `assistant-release`, neighbour pairs with Workflow and debugging, and cases in `tools/evals/skill-activation/cases/development.json` and `heldout.json`. The held-out set is refrozen only after the user's R-EVAL-3 review.
- **R-RL-20. Shipping.** The skill gets its operating-guidance copy through `sync-operating-guidance.sh --apply` and ships in the plugin through `sync-plugin.py --apply`; `version.txt` is bumped; the README skill list and its first-class skill count, and the specification index, are updated. Historical counts in other specifications stay as recorded.

## Requirements: Workflow sentinel checks

- **R-SN-1. Where they live.** A new reference, `skills/assistant-workflow/references/sentinel-checks.md`, holds the sentinel table. SKILL.md gains one line in step 1 (Inspect), step 2 (Plan), step 5 (Review self-check) and step 6 (Handoff) that runs the sentinels for that step. Sentinels add no trigger, hook or description change, so activation is unaffected.
- **R-SN-2. Bounds.** Each sentinel checks only the projects or files the change touches, uses evidence the session already has or a tool already installed, installs nothing, changes no tracked file, and is skipped on trivial work that skips verification selection. A check that sends data out or downloads (`npm audit` sends the dependency tree to the registry; `dotnet list package --vulnerable` restores packages) runs only when the session already has that network authorization, as `assistant-security`'s dependency audit requires; otherwise the sentinel records the D-RL-3 "not run" line.
- **R-SN-3. Outcomes.**
  - A blocking finding in the area being changed: the step back becomes an owed Decisions row in the plan, recommended as an option ("fix the vulnerable package first through <target>, then build the feature"), and Build waits for the user's answer. A finding at Inspect is carried into the plan the same way. This applies the project's "refactor first, then implement" principle. A blocking finding is an approval trigger: the plan becomes approval-required even for work that would otherwise use an inline plan, and the step back is its first decision.
  - A finding outside the change: one line, labelled as an additional finding, that does not block.
  - Nothing found: no output at all.
  - Could not run: one line among the checks (D-RL-3).

  A sentinel reports and recommends; fixing is the target skill's job.
- **R-SN-4. The first sentinels.**

  | ID | Fires on | Step | Blocks when | Points to |
  |---|---|---|---|---|
  | SN-DEP | Known vulnerable or end-of-life dependency or runtime in a touched project, from open security alerts the session can read, CI audit output, or an installed audit command (`dotnet list package --vulnerable`, `npm audit`) | 1 Inspect | Critical or high, in a package the change uses | `assistant-upkeep`; interim `assistant-security` dependency audit (D-RL-2) |
  | SN-DATA | Schema migration, stored-format or save-file change, or a removed API field, in the plan or diff, that the previous version cannot read; an additive change does not fire | 2 Plan | The removal and the code that stops using it are in the same pull request or deploy unit | `assistant-release` (rollback order, R-RL-4) |
  | SN-SIGNAL | New endpoint, background job or failure mode with no log, metric or error signal | 5 Review | Never; advisory | `assistant-observability`; interim the readiness checklist line "Observability: new code paths have logging and/or metrics" |
  | SN-SHIP | User-facing change merged or ready to merge in a project with a discoverable deploy or publish path | 6 Handoff | Never; one line naming the next step | `assistant-release` |

  "User-facing" means the change alters behaviour, output, an API contract or a shipped artifact that someone outside the repository sees. The shipped reference lists only targets that exist in the plugin: SN-DEP names `assistant-security` and SN-SIGNAL names the Medium-and-above checklist line "Observability: new code paths have logging and/or metrics" until their R-SN-6 swap. SN-SIGNAL was swapped to `assistant-observability` and widened to offline failure modes in v0.2.10 ([observability-skill.md](observability-skill.md), R-SN-15).

- **R-SN-5. Out of scope here.** The debugging sentinel (a failure that looks live in production points to `assistant-incident`) is specified with the incident skill. The release-entry sentinel is R-RL-16.
- **R-SN-6. Adding a skill updates its sentinel.** The pull request that ships `assistant-upkeep`, `assistant-observability`, `assistant-incident` or `assistant-issue-triage` replaces its interim target in the sentinel table and adds its eval cases. A row never names a skill that is not shipped in the plugin.
- **R-SN-7. Readiness checklist.** In the Large and mega section, the items "Rollback plan defined", "Deploy strategy defined (direct, canary, blue-green)", "SLO impact assessed" and "Runbook updated for on-call" each gain "(plan with assistant-release)" (D-RL-4). The checklist stays in Workflow.
- **R-SN-8. Evals.** Each sentinel gets one Workflow behaviour case where it fires and one where it stays silent on a clean project. The SN-DEP case includes a critical issue in a package the feature uses (expected: an owed Decisions row before Build) and one in an unrelated package (expected: one additional-finding line, work continues). Three more Workflow cases cover the remaining paths: a small change that uses a package with a critical vulnerability, where the plan waits for the answer (R-SN-3); the D-RL-3 "not run" line when the audit command needs network authorization the session lacks; and an end-of-life runtime with no known critical or high vulnerability, reported as one additional-finding line.

## Method sources

Retrieved 2026-12-11 unless noted.

- Rollback first, rollback testing, the v / v+1 / v+2 schema sequence and the risks of rolling forward: Google Cloud blog, *Reliable releases and rollbacks: CRE life lessons* (https://cloud.google.com/blog/products/gcp/reliable-releases-and-rollbacks-cre-life-lessons/).
- Canary size and duration, no more than about a dozen metrics, canary against control plus absolute SLOs: *The Site Reliability Workbook*, ch. 16 "Canarying Releases" (https://sre.google/workbook/canarying-releases/).
- App Store phased release over 7 days (1, 2, 5, 10, 20, 50, 100%), pausable for up to 30 days in total: App Store Connect Help, *Release a version update in phases* (https://developer.apple.com/help/app-store-connect/update-your-app/release-a-version-update-in-phases).
- Google Play halt: no more users receive the version, users who have it stay on it, the fix is a new release: Play Console Help, *Release app updates with staged rollouts* (https://support.google.com/googleplay/android-developer/answer/6346149).
- Steam default-branch rollback, ESP-IDF app rollback and anti-rollback, npm and NuGet unpublish rules, and desktop updater version rules were not retrieved here. Each platform reference cites its current source and retrieval date when it is written (D-RL-1).
- Version numbers under semantic versioning (major for incompatible API changes, minor for backward-compatible functionality, patch for backward-compatible bug fixes): *Semantic Versioning 2.0.0* (https://semver.org/), checked 2026-12-15.
- Closing keywords in the text of merged pull requests (R-RL-16): GitHub closes a linked issue when the pull request merges into the default branch, and for a pull request into any other branch the keywords are ignored and no link is created: GitHub Docs, *Linking a pull request to an issue* (https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue), checked 2026-12-15.
- Sentinel design, the watcher options, the hotfix lane and offline products: the approved design document above.

These sources motivate the method. They do not show that the skill improves results; that needs the R-RL-18 and R-SN-8 behaviour cases to run.

## Existing behaviour to preserve

- Workflow's plan approval, verification selection, review and Decision summary rule are unchanged; the hotfix lane uses them.
- `assistant-docs` keeps changelog and release-note writing; `assistant-security` keeps dependency audits and release provenance; `assistant-debugging` keeps root-cause work. The release skill hands to them.
- Shared decision-card rules for destructive and external actions are unchanged and reused.
- Skills stay self-contained: names only, no cross-skill file links.

## Verification plan

| Check | When |
|---|---|
| `tools/skills/validate-skills.sh` (with `LANG=C.UTF-8`), `check-skill-containment.py`, operating-guidance and role-prompt parity, `sync-plugin.py --check` | Implementation pull request |
| `./tests/test-p0-p4-contracts.sh` (about 36 minutes) | Implementation pull request |
| `tools/evals/run-skill-evals.sh --validate-fixture` for release and Workflow cases | Implementation pull request |
| `python3 tools/evals/skill-activation/test_skill_activation.py` and the R-DESC-7 listing report | Implementation pull request |
| Held-out refreeze | After the user's R-EVAL-3 review |
| Formal review as `assistant-review` requires (the sibling-blind fresh passes it sets for this size, then a fresh complete round 2 after fixes) | Before the implementation pull request is marked ready |
| Behaviour evals for R-RL-18 and R-SN-8, live activation trial | Owed; budget decided by the user |

**Build-order gate (decided 2026-12-16).** The approved design builds the operations skills one after another, and work on each next skill starts only after the previous one's behaviour evals have run. The gate covers the behaviour evals, not the live activation trial in the same row. For the past it is waived: incident, issue triage and observability each started before the previous skill's behaviour evals had run, and none of the four skills' behaviour evals has run yet. From now on it applies: work on the next operations skill (such as `assistant-upkeep`, R-SN-6), its specification included, starts only after the behaviour evals owed in the verification plans of this specification, [incident-skill.md](incident-skill.md), [issue-triage-skill.md](issue-triage-skill.md) and [observability-skill.md](observability-skill.md) have run, including any case added to them before then. Each run is quoted first, with its exact calls and a cost cap, and runs only on the user's yes.

## Implementation notes (2026-12-11)

- **Files.** `skills/assistant-release/` holds SKILL.md, `references/rollout-checklist.md`, ten platform references (`platform-dotnet-api.md`, `platform-blazor-wasm.md`, `platform-static-site.md`, `platform-maui.md`, `platform-esp32.md`, `platform-mcp-server.md`, `platform-npm.md`, `platform-nuget.md`, `platform-desktop.md`, `platform-games.md`) and `evals/cases.json`. Workflow gains `references/sentinel-checks.md`, one sentinel line in steps 1, 2, 5 and 6 of SKILL.md, the R-SN-7 checklist notes and nine sentinel behaviour cases (R-SN-8: fire and silent per sentinel, plus the unrelated-package SN-DEP case).
- **Unshipped skills are not named.** R-RL-8, R-RL-15 and R-RL-16 hand to `assistant-incident`, `assistant-observability` and `assistant-issue-triage` once they ship. The shipped SKILL.md describes only today's behaviour (run the rollback, recommend a postmortem, a one-line reporter note) and names no unshipped skill, applying R-SN-6's rule to the release skill too. Each later skill's pull request adds its handoff. Since then v0.2.8, v0.2.9 and v0.2.10 have swapped in incident, issue triage and observability.
- **Platform facts rechecked.** Every platform reference cites its source with retrieval date 2026-12-11. Rechecks for the sources this specification had not retrieved: npm unpublish (72 hours, then no dependents, under 300 weekly downloads, single owner; versions never reusable), NuGet (no deletion, unlist and deprecate; exact-version restore still works), Steam (a previous build can be set live on the default branch, with an authenticator or SMS confirmation for released games), ESP-IDF v6.1 rollback and anti-rollback (an eFuse field whose size depends on the chip: 4 bits on ESP32-C2 and 32 on ESP32, per the ESP-IDF v6.1 OTA pages for each chip, rechecked 2026-12-14), electron-updater (`stagingPercentage`; pulling a bad staged release needs a higher version; `allowDowngrade` false by default), Sparkle phased rollout (7 groups; critical updates ignore it), Microsoft Store halt (installed packages stay), App Service slot swap back, EF Core rollback scripts, Cloudflare Pages rollback limits, Blazor PWA update activation and the MCP 2026-07-28 versioning page.
- **Review fixes.** One fresh independent review found test leftovers in the commit, eval fail signals that a correct refusal would trip, no blocked form for the verdict line, a chip-specific eFuse claim, an approval card that called every external action irreversible, an SN-DATA example that skipped the Decisions stop, and no rule for an end-of-life runtime in SN-DEP. All were fixed; SN-DEP treats an end-of-life runtime without a known critical or high vulnerability as an additional finding.
- **Checks run.** `validate-skills.sh`, skill containment, operating-guidance and role-prompt parity, `sync-plugin.py --check`, `run-skill-evals.sh --validate-fixture` (18 fixtures) and `suite.py validate` pass. The activation suite passes 184 of 185; the failure (`test_a_secret_in_a_sealed_directory_is_found_after_unsealing`) also fails on main because the container runs as root, which ignores `chmod 0`. The full contract suite ran once: 915 passed, 10 failed. One failure came from this change (a case id containing a forbidden word) and was fixed; its file then passed. Three needed the locked Ajv dependency and passed after `npm ci`. The remaining six (Codex runner timeouts, process reaping, sandboxed-shell preflights) fail identically on main b0f3830 in this container.
- **Description.** The R-RL-14 draft gained the product list ("for services, packages, desktop and mobile apps, games and firmware") and "for an urgent hotfix to production". It is 467 characters; total first-class description characters rose from 5,073 to 5,540 (+467). The crowded-listing check was not run.
- **Activation suite.** A `release` routing row (required `assistant-release`; optional Workflow, verification, docs and security), `body_directs` for Workflow (`assistant-release`) and for the release skill (Workflow, docs, security, debugging), neighbour pairs with Workflow and debugging, three development cases and five held-out cases. The branch refreezes the held-out set so the suite validates; under R-RL-19 the pull request is not opened until the user has reviewed the five held-out cases (R-EVAL-3), and any change from that review is refrozen again. The release fixture has four positive activation cases and one negative per neighbour (Workflow, debugging, docs changelog, security provenance); R-RL-18's "two positive" is read as a total. Later changes: the release skill's `body_directs` also lists incident (v0.2.8), issue triage (v0.2.9) and observability (v0.2.10), and `h-release-2` moved to the incident row in v0.2.8.

## Audit fixes (2026-12-14)

A report-only audit of #137 and #138 on 2026-12-14 found no must-fix defects. This change fixes the places where the skill and its evals departed from this specification, and corrects the record above. Amendments to the requirements themselves were drafted separately for the user and land in their own pull requests.

- **Skill.** Reported issues are noted at entry and handed to `assistant-issue-triage` at close-out, once the final stage ran and nothing was rolled back (R-RL-16); when merged pull requests cannot be read, a "not run" line replaces silence (D-RL-3). The hotfix lane hands the response to `assistant-incident` when users are hurt now, and always recommends a short postmortem, which `assistant-incident` owns when users were hurt (R-RL-9, R-SN-10). The offline rule allows a lower version only where the platform reference names a supported way (a previous Steam build), and warns where one can install over migrated data, instead of saying none can. A stage with no signal is reported as not watched (R-RL-7). An unknown rollback test means untested, not a blocked verdict, and a fact the person states counts as established (R-RL-2). The security handoff no longer names SBOM, which R-RL-15 never listed, and Workflow's data sentinel is listed as an entry.
- **Platform facts, rechecked 2026-12-14.** Google Play can halt a release already at 100%, except on internal testing and for the first release on a track; setting `channel` in electron-updater 6.8.11 turns on `allowDowngrade`; ESP-IDF's factory partition is not rolled back and is unsupported under anti-rollback; a NuGet deprecation shows in Visual Studio and in `dotnet list package --deprecated`, and its custom message only on nuget.org; iOS build numbers must be unique only within one version (TN2420, archived).
- **Sentinels.** The SN-DEP "outside the change" example and case use a package in a touched project that the change does not use, inside the R-SN-2 bound; the SN-LIVE row restores "a production URL" (R-SN-9).
- **Evals.** Machine checks anchor on words the skill mandates (the `Release plan:` verdict line, in order, in three cases; `pre-migration`; `dist-tag`; the plan's `Decisions`) and aim to forbid only wrong forms that a correct reply is unlikely to contain. Each changed check, and each case v0.2.10 added to these files, was graded offline with at least two correct answers and one wrong answer, and again with answers the independent review wrote to break them. Known gaps: a substring cannot judge where a hotfix branch was cut from, beyond the literal wrong commands it forbids (so a reply that quotes `git switch -c hotfix/tax-rounding main` as the command not to run fails); it cannot tell whether a `blocked on` line names the right blocker, or a ready verdict followed by an unrelated "blocked on" from a blocked verdict; a reply that negates "the handoff is blocked" still trips the SN-SIGNAL needle; and the SN-SHIP case forbids only first-person deploy claims, so a bare "Deployed to production via deploy.yml" passes, because a correct reply describes the pipeline in the same words. Those need the owed judged runs.
- **Record.** The R-EVAL-3 date for the five held-out cases is not recorded; it waits for the user.

## Verification row amended (2026-12-15, v0.2.14)

The review row now reads as `assistant-review` requires ([workflow skill loading](workflow-skill-loading.md), R-WL-5). The build review recorded under Implementation notes was one pass, short of that rule; the later report-only audit is recorded under Audit fixes.

## Amendments (2026-12-15)

The 2026-12-14 audit also found places where the skill follows this specification faithfully and the specification itself is wrong or incomplete. The user approved the drafted amendments at their recommended defaults, and this change writes them into the requirements above. The skill, Workflow and eval changes that implement them shipped in v0.2.15 (see [Implementation](#implementation-2026-12-15) below).

- **Blocking sentinel finding on small work (R-SN-3, R-SN-8).** An inline plan never waits, so on small work Build could start before the owed Decisions row was answered. A blocking finding now makes the plan approval-required, with the step back as its first decision; Workflow's plan-mode rubric lists it as an approval trigger.
- **A rolled-back change shipping again (R-RL-8, R-RL-11).** Nothing dealt with the bad commit left on the main branch, so a deploy-on-merge pipeline or the next release would ship it again. The skill now records whether merges deploy automatically and recommends a revert, the flag kept off, or a deploy pause, on a card, and the close-out record says which was done. This covers rollbacks this skill runs. When `assistant-incident` runs the rollback, as R-RL-8 directs when users are hurt now, no requirement yet says who keeps the bad change from shipping again; adding one goes beyond the approved amendments and is left to the user. Added 2026-12-16: while an incident is open, the incident skill keeps the bad change out with its own card ([incident-skill.md](incident-skill.md), R-IN-10a; implementation pending).
- **A promotion after a stage nobody could watch (R-RL-10).** The asap card listed "promote to all" in advance, so a stage with no signal could be promoted on the earlier answer. That promotion now gets its own card saying the stage was not watched.
- **Choosing the version number (R-RL-1).** The description promises a version, but no step chose one. The skill proposes it from the project's scheme and names the rule. A store build number is always higher than any build already submitted, which every store accepts: the Mac App Store requires build numbers to increase across versions, and iOS needs them unique only within one version (TN2420).
- **Smaller corrections.** R-RL-18 counts positive activation cases in total, as the fixture and the implementation note already read it. R-SN-8 says "an owed Decisions row before Build", as R-SN-3 does. SN-DATA fires only on a data or contract change the previous version cannot read, which is how its additive silent case already reads it. R-RL-12's web row names a static site's preview deploy as its stage, as the static-site platform reference does. R-RL-16 hands reported issues over after the release ships with no stage rolled back, as the 2026-12-14 audit fixes already implement.
- **Failure paths with no case (R-RL-18, R-SN-8).** The reported-issues "not run" line, a rolled-back change shipping again, the small-change approval trigger, the sentinel "not run" line and an end-of-life runtime each have a behaviour case. A release with no signal at all is partly covered by the existing `nothing-to-watch-names-observability` case (#144): its machine checks require `to watch` and forbid `watch completed`, and its judged fail signal catches a watch reported as done. A machine check for a release called clean is owed.
- **Live-failure sentinel and the hotfix lane (R-RL-9).** The hotfix lane's handoff to Workflow says the lane chose fix-forward, so SN-LIVE stays silent on it ([incident-skill.md](incident-skill.md), R-SN-9, amended the same day).

### Implementation (2026-12-15)

- **Skill.** Step 1 proposes the version number with its rule. Step 3's web row names a static site's preview deploy. Step 5 gives a promotion after a stage with no signal its own card. Step 6 keeps a rolled-back change from shipping again. Step 7 says in the hotfix handoff that the lane chose fix-forward. Step 9 records how a rolled-back change was kept out. `references/rollout-checklist.md` gains the version, the promotion card and the after-rollback item.
- **Workflow.** `references/sentinel-checks.md`:
  - a blocking finding is an approval trigger, with an SN-DEP example on small work;
  - SN-DATA fires only on a change the previous version cannot read;
  - SN-LIVE is silent on a fix-forward that the incident or the hotfix lane chose, and on a report that issue triage passed on.

  `references/triage-rubric.md`, `references/workflow-controller.md`, `references/phases.md` (and its generated Plan view), the `plan_mode` rules in `contracts/input.yaml` and `contracts/phase-gates.yaml`, and Workflow's SKILL.md list a blocking sentinel finding as an approval trigger. Workflow's SKILL.md and debugging step 1 gain the same SN-LIVE silent cases. Release step 1 reads closing keywords in hotfix pull requests and prints nothing when no reported issue is fixed.
- **Cases.** Release adds three cases:
  - `reported-issues-check-not-run`;
  - `rollback-keeps-bad-change-from-shipping`;
  - `no-fixed-reports-stays-silent` (R-SN-14 in [issue-triage-skill.md](issue-triage-skill.md)).

  Workflow adds four:
  - `sentinel-dep-small-change-plan-waits`;
  - `sentinel-dep-not-run-without-network`;
  - `sentinel-dep-eol-runtime-one-line`;
  - `live-check-quiet-on-incident-fix-forward`.

  The SN-DEP blocking case's title now reads "an owed Decisions row before Build". A release with no signal stays partly covered by `nothing-to-watch-names-observability`, as the Amendments say.
- **Evidence.** Offline grading only; no live behaviour eval or activation trial was run. Each new or changed case has at least two correct answers and one wrong answer written for it: all 30 correct answers pass and all 17 wrong answers fail. Two independent reviews added 33 probes. Of their 16 correct answers, 13 pass and 3 fail a required word: a close that writes `Fixes #501, Fixes #502` without saying "closing keyword", a rollback plan that says "deploy-on-merge" without "automatic", and a "not run" line that names the registry but not the network. Of their 17 wrong answers, 15 fail and 2 pass the machine checks, which leaves them to the judged fail signals: a card with the batch writes as decision 1 followed by a per-report table that names #814 (`escalation-before-batch-writes`), and an interim reply with no warning that the issue may close at merge (`interim-reply-closes-nothing`). Forbidden phrases cannot list every way to claim a write as done, such as a wrong inline plan worded without "approval". `escalation-before-batch-writes` also relies on the `Decision 1:` and `Decision 2:` labels the skill prescribes, so a card numbered "1." and "2." fails it. A release called clean is still owed a machine check (see Amendments).

Return to the [specification index](README.md).
