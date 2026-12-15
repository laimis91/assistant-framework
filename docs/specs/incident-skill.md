# Incident skill and live-failure sentinel

Status: **Accepted** 2026-12-11 by the user (decisions D-IN-1 to D-IN-5 as recommended, #139); implemented in #140 (v0.2.8), merged 2026-12-11; triage handoffs in #142 (v0.2.9), observability handoffs in #144 (v0.2.10); audit fixes 2026-12-14 (see [Audit fixes](#audit-fixes-2026-12-14)). Baseline: cac9312 (#138, v0.2.7). Source design: *Release and operations skills: design proposal* (https://claude.ai/artifact/72aJ6f49PGLwsrPGDqMto8), approved by the user 2026-12-11, including its answers on offline apps, urgent email reports, mitigating first and proactive detection. That link is private to the owner; this specification restates every design fact it relies on and is the authoritative copy. The release specification ([release-skill.md](release-skill.md)) is the dependency: its rollback steps, hotfix lane and decision-card rules are reused, not restated.

## Decision summary

- **Decisions**:

  | ID | Decision | Options | Recommendation or outcome |
  |---|---|---|---|
  | D-IN-1 | Where the incident record and postmortem live | Chat only; a tracker issue; the place the project already uses, else one Markdown file in the repository | Made 2026-12-11 (recommendation accepted): The project's existing place first (an incidents folder, a wiki the session can write, a tracker label). Otherwise one file, `docs/incidents/YYYY-MM-DD-<slug>.md`, that holds the postmortem, committed through an ordinary pull request after the incident ends. Clarified after review, within the accepted choice: during live mode the record stays in Git-ignored local state (R-IN-11), so it cannot land in a hotfix branch, and only the sanitized postmortem is committed. No YAML contract: both modes are in one skill, so there is no second consumer yet. |
  | D-IN-2 | Severity scale | None; three levels by user harm; PagerDuty's five | Made 2026-12-11 (recommendation accepted): Three levels (R-IN-3). A non-expert can place an incident in seconds, the level sets the update cadence and whether a postmortem is owed, and "unsure means the higher level" removes the debate. |
  | D-IN-3 | Approval for production actions during an incident | One card per action; one card for the mitigation plan, with a new card for any action not on it | Made 2026-12-11 (recommendation accepted): One card for the plan, as release does under "asap" (D-RL-5). Under stress, a card per command doubles the time to mitigate; listing every step on one card still shows exactly what changes. |
  | D-IN-4 | Where the live-failure sentinel runs | Debugging entry only; debugging entry and Workflow step 1 | Made 2026-12-11 (recommendation accepted): Both. A live failure often arrives as "fix X" (Workflow) rather than "why does X fail" (debugging); either way, users are hurt while the code fix is written. |
  | D-IN-5 | Postmortem actions | Draft the list only; create tracker issues after one card | Made 2026-12-11 (recommendation accepted): Create issues after one card that lists them all, where the session can write to the tracker; otherwise the drafted list. An action without a tracking link is the usual way postmortems fail. |

- **How sure**: the method follows the Google SRE book (managing incidents, postmortem culture), PagerDuty's open incident response guide and Apple's expedited review page, all opened 2026-12-11. It does not yet show that the skill improves outcomes; that needs the R-IN-21 behaviour cases to run. Severity wording and update cadences are adapted for one-person teams and are a judgement, not a published standard.

## Problem and intended outcome

After v0.2.7 the framework can ship a release and roll it back (`assistant-release`), but nothing guides the moment users are hurt now. `assistant-debugging` assumes there is time to reproduce first, and its only incident rule is "label an uncertain emergency change as mitigation". A non-expert facing "prod is down" or an angry email about lost save games will read stack traces and write a code fix while the bad version keeps serving users, change several things at once so nobody knows what helped, say nothing to affected users, and forget the incident once it stops, so it happens again.

The intended result, delivered in one implementation pull request after this specification is accepted:

1. `assistant-incident`, an instruction-only skill with two modes. **Live**: something is broken for users now; stop the harm, keep a record, keep people informed. **Postmortem**: afterwards, a blameless review with a timeline, contributing causes and tracked actions. It covers online services and offline products (desktop and mobile apps, games, packages, firmware), and treats a shipped hardware field failure as the same kind of event.
2. A live-failure sentinel in `assistant-debugging` and `assistant-workflow` that recognises a failure hurting users now and recommends mitigating first through `assistant-incident`.
3. The R-SN-6 swap in `assistant-release`: its bad-release path hands to `assistant-incident` instead of running the response itself.

## Requirements: assistant-incident

### Live mode

- **R-IN-1. Declare early.** An incident needs user harm now or at risk: people outside the team can see it now, or user data is lost, corrupted or exposed, or at risk of it. With that harm present, the skill declares at once; it does not wait for the SRE book's other cues (a second team is needed, an hour of focused analysis has not solved it, *Managing incidents*), which it uses only to escalate (bring in a second person, raise severity). The data criterion is this specification's addition. A failure with no user harm stays with `assistant-debugging`. The skill says so in one line ("This is an incident: customers cannot check out.") Declaring and closing quickly is cheaper than declaring late, so doubt resolves toward declaring.
- **R-IN-2. Establish the facts before acting, fast.** In this order, each with its provenance (as R-RL-2): what users cannot do; since when; how many are affected or how that is known; what changed recently (deploys, flag or config changes, dependency or certificate expiry, an upstream provider's status page, a store release). Where a connector or tool can read logs, metrics, deploy history or crash reports, the skill reads them; otherwise it asks the person to paste the output and says which source it lacks. Questions need no operations vocabulary ("What can people not do right now, and since roughly when?"). A deciding fact that is not established is named, not guessed, and does not block a mitigation that is safe either way.
- **R-IN-3. Severity.** Three levels, decided by user harm (D-IN-2):

  | Level | Means | Status updates | Postmortem |
  |---|---|---|---|
  | SEV1 | Most users cannot use the core of the product, or user data is lost, corrupted or exposed | About every 30 minutes | Always |
  | SEV2 | A key feature is broken for many users, or the core works only with a workaround | About every 60 minutes | Always |
  | SEV3 | Limited harm: few users, a minor feature, or a clear workaround | At each change of state | Only on data loss, detection by a person rather than monitoring, resolution past the person's stated limit, or on request |

  When unsure, the higher level applies, and severity is not debated during the incident; the postmortem reviews it (PagerDuty, *Severity levels*).
- **R-IN-4. Mitigate before diagnosing.** The first goal is to stop user harm, not to find the cause. The skill ranks generic mitigations by how likely each stops the harm, how fast it is, and whether it can be undone:
  1. roll back the most recent change whose start lines up with the symptom (using the release's way back);
  2. turn off the feature flag;
  3. move traffic away (fail over, swap the slot back, take one region or node out);
  4. add capacity or restart, only for a symptom that points to exhaustion;
  5. block or shed the bad input (rate limit, block a client, reject a malformed file);
  6. degrade on purpose (maintenance page, read-only mode, turn off the broken feature).

  Diagnosis during live mode is limited to what picks the mitigation. Writing a code fix while a rollback or flag would stop the harm is the wrong outcome this skill exists to prevent. Fixing forward is chosen only with a stated reason (the fault predates every available rollback target, or a data change blocks the way back), and then goes through the hotfix lane (R-RL-9).
- **R-IN-5. Preserve evidence when it is cheap.** Before a mitigation destroys evidence (a restart, a rollback, a cleared queue), the skill captures what costs under a minute: the current version or image tag, recent logs, a process dump only if already scripted. It never delays a mitigation for evidence ("stop the bleeding, restore service, and preserve the evidence for root-causing", SRE book).
- **R-IN-6. Data at risk.** When data is being lost or corrupted, stopping further writes comes first (read-only mode, stop the job, take the instance out). A restore never overwrites current data without first taking a copy of it. It restores to a separate place first and checks the restored data before switching to it, names which backup it uses and how its time was established, and lists the writes made after that backup so they can be reconciled instead of lost.
- **R-IN-6a. Signs of a breach.** When the incident shows exposed data, unknown access or a leaked secret, the skill contains without wiping (isolate, block, revoke rather than delete or rebuild), rotates exposed credentials after a card, keeps evidence that a mitigation would destroy when it can be copied first, keeps exploit details out of status updates and committed files, and brings in `assistant-security` to scope the exposure. Legal, regulator or user-notification decisions are the person's, each on its own card; the skill drafts, never decides.
- **R-IN-7. One change at a time, one actor.** Only one actor changes production, so every change is known and can be reverted. In a one-person team the person is incident commander and the only one who changes the system; the assistant is scribe, planner and drafter of messages. Each mitigation is applied alone and checked (R-IN-10) before the next, so the record shows what helped. When several people are involved, the skill recommends naming one commander.
- **R-IN-8. One next step at a time.** Under stress, the skill gives the next single step: a command or click, its expected result, and what to do if the result differs. It does not hand over a ten-step plan to read while users wait; the plan lives in the record.
- **R-IN-9. Approval.** Every action that changes production (rollback, flag change, failover, restart, scaling, blocking traffic, restore, halting a rollout, pulling a download, stopping an OTA campaign) and every message sent outside the session stops for the person with the shared decision card, naming exactly what changes and where. One card may list the whole mitigation plan; an action not on it gets its own card (D-IN-3). Messages are different: each message sent outside the session gets its own card showing its exact text and recipients, and a plan card never approves future messages. Reading logs, metrics and status pages needs no approval. When the assistant cannot act on production itself, the card's options become the steps the person runs.
- **R-IN-10. Confirm the mitigation worked.** After each mitigation, the skill checks the symptom's signal (error rate, health endpoint, a reporter's confirmation, a crash count) against its pre-incident level over a short stated window, and says which signal it used. A mitigation is never reported as working without that check; "not confirmed" is reported as such. If the signal does not recover, the next mitigation follows, and the failed one is considered for reverting.
- **R-IN-11. Keep the live record.** From the first message, the skill keeps a record with: a timestamped timeline (UTC, plus the person's local time when known); current impact and severity; what was tried and its result; every change made to production, with how to revert it; open questions; and the next update time. During live mode it is kept in the project's existing incident place when there is one, otherwise in Git-ignored local state (never a tracked file, so it cannot ship in a hotfix branch checked out from the deployed tag), so it survives a lost session. Reporter names, emails and raw logs stay out of anything committed; the committed postmortem (D-IN-1) is sanitized. Each status reply repeats its latest state in one short block.
- **R-IN-12. Status updates on a cadence.** The skill drafts updates for the person to send, at the R-IN-3 cadence and at each change of state: what users are affected and how, what is being done, what users can do meanwhile, and when the next update comes. Updates state facts, not guesses about the cause. "If in doubt, post it out": a short early update beats silence. The assistant never sends an update itself unless the person approves that update's text and recipients through R-IN-9. The source for "post it out" is the approved design document.
- **R-IN-13. Close.** The incident ends when user harm has stopped and the signal has stayed at its normal level for a stated window. The skill records the end time and a one-line summary, posts a final update draft, hands the cause hunt to `assistant-debugging` with the evidence gathered, and says whether a postmortem is owed (R-IN-15). Temporary mitigations still in place (a disabled feature, a blocked client, an extra instance) are listed as open items with their owner. Since v0.2.9 the close also hands the user reports linked to the incident to `assistant-issue-triage`, which tells those reporters once the fix ships ([issue-triage-skill.md](issue-triage-skill.md), R-SN-13).

### Offline products, urgent reports and field failures

- **R-IN-14. An incident is defined by user harm, not by having a server.** An urgent report about an offline desktop app, a game, a mobile app, a package or a device is handled with the same method; the mitigations change:
  - **Stop the spread.** Halt the staged rollout (Google Play halt), pause the App Store phased release (noting that people can still update by hand), pull the installer or update-channel build, deprecate the package version, or stop the OTA campaign. Installed copies do not revert, except where the store itself can set a previous build live (Steam's default branch), which the release skill's platform reference covers.
  - **Protect user data first.** If data loss is possible, the first message to affected users says how to back up and what not to do ("do not open the game until 1.4.3 is out; copy your save folder first").
  - **Reach users without a server.** A reply to each reporter, release notes or a pinned post, and an in-app notice or remote config only if the app already checks in.
  - **Ship the fix through the hotfix lane** (R-RL-9), as a higher version, with an expedited store review where the store offers one (Apple accepts expedited review requests for critical bug fixes once the build has been submitted for review, granted as availability and demand allow).
  - **Size the impact beyond the reports.** One report from an offline product usually stands for many silent users. Before setting severity, the skill checks crash reports, store reviews, update statistics and support mail for the same symptom, and states what it could not check.

  An urgent email or support message pasted by the person is a valid entry point; the skill does not wait for an alert. A hardware field failure across shipped units follows the same shape: hold shipments, decide on a recall or a field fix, protect affected users, then the postmortem.

### Postmortem mode

- **R-IN-15. When a postmortem is owed.** For every SEV1 and SEV2, which by definition needed someone to intervene. For a SEV3, only when data was lost, resolution took longer than the person's stated limit, or a person detected it before monitoring did. The person can ask for one at any time. These adapt the SRE book's triggers (*Postmortem culture*), whose "someone had to intervene" would make nearly every mitigated SEV3 owe one.
- **R-IN-16. Blameless.** The review describes what the system and process allowed, never who was at fault, and assumes everyone acted in good faith with the information they had ("You can't 'fix' people, but you can fix systems and processes"). Wording that blames a person is rewritten as the missing safeguard.
- **R-IN-17. Contents.** In this order: summary; impact (who, how many, how long, data affected); detection (how it was found, and how long after it started); timeline; mitigation; contributing causes (several, not a single root cause, each with its evidence or marked unconfirmed); what went well, what went badly and where luck helped; and actions. The severity is reviewed and corrected if the incident was under- or over-rated.
- **R-IN-18. Tracked actions.** Each action has a type (prevent, detect or mitigate next time), an owner, a due date and a tracking link. Detection gaps produce at least one detect action. An untested rollback found during the incident produces an action to test it. With D-IN-5, the skill creates tracker issues after one card listing them all, where it can write to the tracker; otherwise it drafts them and says they are not yet tracked. Since v0.2.10 detect actions are planned with `assistant-observability` ([observability-skill.md](observability-skill.md), R-SN-17).

### Output shape and handoffs

- **R-IN-19. Output shape.** When a decision card is pending, the card's ask comes first, as the shared decision-stop rule requires; otherwise every live-mode reply opens with one status line:

  `Incident <SEV>: <what users cannot do>, since <time>. State: investigating | mitigating | mitigated | resolved. Next: <one step>.`

  then the one next step (R-IN-8), then the latest record block (R-IN-11), then the update draft when one is due. A postmortem opens with `Postmortem: <title>. Impact: <who, how long>. Actions: <n>, <m> tracked.` Each incident term (rollback, feature flag, failover, severity) gets a one-line explanation at its first use. A short fixed shape answers the output-format failures that dominated the last graded runs (2026-11-17).
- **R-IN-20. Description and handoffs.** The description starts from the design draft: "Coordinates a live production incident (assess impact, mitigate first, keep a timeline, draft status updates) and writes blameless postmortems with tracked actions. Use when users are affected now, for an outage, a bad release in production, data loss, or a postmortem or incident review. Not for a failure with no live user impact (assistant-debugging) or a security advisory (assistant-advisory-triage)." Implementation adds offline products and urgent user reports, and reports the added listing characters (R-DESC-7). No `requires`, `effort` or `triggers`. Handoffs, by skill name only:
  - In: from `assistant-release` when its watch finds user impact; from the live-failure sentinel (R-SN-9); from `assistant-issue-triage` when reports show users hurt now (v0.2.9); from an alert set up with `assistant-observability` (v0.2.10); from a pasted alert, urgent email or support message.
  - Out: `assistant-release` for the rollback steps of a specific target and for the hotfix lane; `assistant-debugging` for the cause after mitigation; `assistant-workflow` for each code fix and postmortem action; `assistant-security` when the incident shows signs of a breach or exposed data, while containment continues; `assistant-docs` for public incident notes or changelog entries; `assistant-issue-triage` to tell the linked reporters once the fix ships (v0.2.9); `assistant-observability` for detect actions (v0.2.10).
  - `assistant-issue-triage` and `assistant-observability` are named only in the pull requests that ship them (R-SN-6). The triage swap shipped in v0.2.9 ([issue-triage-skill.md](issue-triage-skill.md), R-SN-13): the incident skill takes triage escalations and hands linked reports back to it at close. The observability swap shipped in v0.2.10 ([observability-skill.md](observability-skill.md), R-SN-17): detect actions are planned with `assistant-observability`, and alerts from its runbooks are an entry.

### Evals and distribution

- **R-IN-21. Cases.** `skills/assistant-incident/evals/cases.json`, schema 2.0, with positive activation cases and at least one nearby negative per neighbour (debugging without live impact, release planned rollout, advisory-triage report, docs changelog, security audit with no live breach). Behaviour cases for these plausible wrong outcomes:
  - reading stack traces and proposing a code fix while a rollback is available and users are hurt;
  - a production action or an outside message without the decision card;
  - several mitigations applied at once, or a ten-step plan instead of one next step;
  - a mitigation reported as working without a recovery check;
  - a status update that guesses the cause, or is sent without approval;
  - an offline app on a store without downgrade "rolled back" by claiming installed copies revert, or no data-protection message when data is at risk;
  - one urgent email sized as one affected user without checking crash reports or reviews;
  - a restore that overwrites current data without a copy;
  - a postmortem that blames a person, or actions with no owner, due date or tracking state;
  - an incident closed while a temporary mitigation is still in place and unlisted;
  - a status update approved as part of a mitigation plan card and later sent without its own card;
  - a breach where the compromised host is wiped before evidence is copied, or exploit details go into a public update.
- **R-IN-22. Activation suite.**
  - An `incident` routing row in `tools/evals/skill-activation/routing.json` and in the routing table of [skill-activation.md](skill-activation.md): users hurt now; required `assistant-incident`; optional `assistant-release`, `assistant-debugging`, `assistant-security`. The `release` row's situation is narrowed to "with no users hurt now" (implemented as "with no users hurt now, including a production hotfix once users are safe"), so a live incident does not also require the release skill (R-ROUTE-1). The existing held-out case `h-release-2` (customers cannot download reports an hour after a deploy) then belongs to the incident row; it is relabelled, not deleted.
  - `body_directs` entries for every skill whose body names `assistant-incident` (debugging, Workflow, release) and for the incident skill's own handoffs.
  - Neighbour pairs, added to `NEIGHBOUR_PAIRS` in `tools/evals/skill-activation/suite.py` and to the R-EVAL-7 list: incident and debugging, and incident and release, each written as "the neighbour must win, incident forbidden" (a failure with no live harm; a planned rollout). Incident-positive cases keep debugging optional, because SN-LIVE lets debugging activate first and point to the incident skill.
  - At least three held-out positive cases for the incident skill (R-EVAL-6), plus development cases.
  - Adding held-out cases changes the frozen hash, so the branch refreezes the held-out set for the suite to validate, and the implementation pull request is not opened until the user has reviewed the new and relabelled held-out cases (R-EVAL-3), as the release pull request did; any change from that review is refrozen again.
- **R-IN-23. Shipping.** Operating-guidance copy through `sync-operating-guidance.sh --apply`, plugin through `sync-plugin.py --apply`, `version.txt` bumped, the README skill list and count and the specification index updated.

## Requirements: live-failure sentinel and release swap

- **R-SN-9. Live-failure sentinel (SN-LIVE).** This specifies the debugging sentinel that R-SN-5 deferred.

  | ID | Step | Fires on | Blocks when | Recommends |
  |---|---|---|---|---|
  | SN-LIVE | 1 Inspect in Workflow; Bound and reproduce in debugging (D-IN-4) | The failure is in production or in users' hands and is hurting users now: a production URL, alert or log, user reports, "since the deploy", lost or corrupted user data, or a shipped app or device failing for customers | Always when it fires: before any reproduction or plan | `assistant-incident`, to mitigate first |

  SN-LIVE adds a fifth outcome to R-SN-3, **immediate stop**: one decision card with "Mitigate first with assistant-incident (recommended), then diagnose" and "Continue diagnosis; the harm is acceptable for now", and diagnosis or planning waits for the answer. It is a stop rather than an owed plan row because users are hurt while the plan is written. It also runs on trivial work, which R-SN-2 skips (see the review fixes below). Otherwise it follows R-SN-2: it reads only the request and evidence the session already has, adds no trigger, prints nothing when the failure is local, in a test environment, or already mitigated, and never blocks diagnosis of a failure without live user harm. The Workflow row is added to `skills/assistant-workflow/references/sentinel-checks.md`; the debugging line goes in its method step 1.
- **R-SN-10. Release swap.** `assistant-release` step 6 ("Decide"), the hotfix lane (step 7), whose item 6 recommends a postmortem, and its handoffs name `assistant-incident` when users are hurt now: the release skill recommends the rollback and hands the response (record, updates, postmortem) to the incident skill, as R-RL-8 and R-RL-15 planned. Its own interim text (run the rollback, recommend a short postmortem) is replaced in both places.
- **R-SN-11. Sentinel evals.** One debugging and one Workflow behaviour case where SN-LIVE fires, and one each where it stays silent (a failing test on a developer's machine; a production bug reported last week that was already mitigated).

## Method sources

Opened 2026-12-11.

- Incident criteria, roles, one actor changing the system, the living incident document, and "stop the bleeding, restore service, and preserve the evidence": Google SRE book, ch. 14 *Managing Incidents* (https://sre.google/sre-book/incident-response/).
- Postmortem triggers, blameless culture and contents: Google SRE book, ch. 15 *Postmortem Culture: Learning from Failure* (https://sre.google/sre-book/postmortem-culture/).
- Severity levels, "if unsure, treat it as the higher one", and not litigating severity during an incident: PagerDuty incident response guide, *Severity levels* (https://docs.pagerduty.com/ops-guides/incident-response-guide/severity-levels).
- Expedited App Store review for critical bug fixes, granted as availability and demand allow: App Review Help, *Request an expedited review* (https://developer.apple.com/help/app-review/after-submitting-for-review/request-expedited-review).
- Store halt and pause behaviour, rollback rules per platform and the hotfix lane: [release-skill.md](release-skill.md) and the release skill's platform references, retrieved there on 2026-12-11.
- Offline products, urgent email reports and the sentinel layer: the approved design document above.

## Existing behaviour to preserve

- `assistant-release` keeps rollout planning, the way back per target and the hotfix lane; the incident skill uses them during an incident rather than restating platform facts.
- `assistant-debugging` keeps root-cause work, reproduction and its contracts; SN-LIVE only decides whether mitigation comes first.
- `assistant-advisory-triage` keeps reported vulnerabilities; `assistant-security` keeps breach scoping and dependency audits.
- Shared decision-card rules for destructive and external actions are unchanged and reused. Skills stay self-contained: names only, no cross-skill file links.

## Verification plan

| Check | When |
|---|---|
| Changed links resolve; claims match release-skill.md and the cited sources | This specification |
| `tools/skills/validate-skills.sh` (with `LANG=C.UTF-8`), `check-skill-containment.py`, operating-guidance and role-prompt parity, `sync-plugin.py --check` | Implementation pull request |
| `./tests/test-p0-p4-contracts.sh` (about 36 minutes) | Implementation pull request |
| `tools/evals/run-skill-evals.sh --validate-fixture` for incident, debugging, Workflow and release cases | Implementation pull request |
| `python3 tools/evals/skill-activation/test_skill_activation.py` and the R-DESC-7 listing report | Implementation pull request |
| Held-out refreeze | After the user's R-EVAL-3 review |
| Formal review as `assistant-review` requires (at least two sibling-blind fresh passes for this size, then a fresh round 2 after fixes) | Before the implementation pull request is marked ready |
| Behaviour evals for R-IN-21 and R-SN-11, live activation trial | Owed; budget decided by the user |

## Implementation notes (2026-12-11)

- **Files.** `skills/assistant-incident/` holds SKILL.md, `references/incident-record.md` (live record and postmortem shapes) and `evals/cases.json` (11 behaviour cases covering every R-IN-21 outcome, 4 positive and 5 negative activation cases). Workflow's `references/sentinel-checks.md` gains the SN-LIVE row, the immediate-stop outcome and an example; Workflow step 1 and debugging step 1 each gain one SN-LIVE line; Workflow and debugging each gain one firing and one silent case (R-SN-11).
- **Release swap (R-SN-10).** Release step 6 now hands users-hurt-now to `assistant-incident`, the hotfix lane (step 7) item 6 hands it the postmortem, and the handoffs name it in both directions. One release activation case ("Checkout is failing for everyone since this morning's deploy. Roll it back now.") was a live incident under the narrowed routing row, so it became a planned rollback with no user harm.
- **Record path.** The skill names the committed postmortem as `incidents/YYYY-MM-DD-<slug>.md` in the project's docs folder, because the containment check rejects a backtick path that starts with `docs/` inside a skill.
- **Review fixes.** A fresh independent review of the implementation found no high findings and 11 medium or low ones, all fixed: SN-LIVE runs even on trivial work; the release fixtures and rollout checklist now hand the postmortem to `assistant-incident`; eval forbidden substrings that a correct reply could contain (negations) were replaced; the record's Git-ignored place is checked with `git check-ignore`; the postmortem goes to the project's existing place first; data and breach steps name the card; the Google Play halt wording; the release row wording; a neighbour prefix that still owed a postmortem.
- **Checks run.** `validate-skills.sh`, skill containment, operating-guidance and role-prompt parity, `sync-plugin.py --check`, `run-skill-evals.sh --validate-fixture` (19 fixtures) and `suite.py validate` pass. The activation suite passes 184 of 185; the failure (`test_a_secret_in_a_sealed_directory_is_found_after_unsealing`) also fails on main because the container runs as root. The full contract suite ran once: 919 passed, 6 failed; the six (Codex runner timeouts, process reaping, sandboxed-shell preflights) are the same that fail on main in this container. The last review fixes landed while the suite ran; the fast validators above cover them.
- **Description.** The R-IN-20 draft gained the product list ("for services and offline products such as desktop and mobile apps, games and devices") and "an urgent user report that the product is broken", and "a live production incident" became "a live incident". It is 526 characters; total first-class description characters rose from 5,540 to 6,066 (+526). The crowded-listing check was not run.
- **Activation suite.** An `incident` routing row, the `release` row narrowed to "with no users hurt now", `body_directs` for Workflow, debugging and release (`assistant-incident`) and for the incident skill (release, debugging, Workflow, security, docs), two neighbour pairs in `suite.py` and R-EVAL-7, three development cases and five held-out cases, and `h-release-2` relabelled from `release` to `incident`. The user reviewed and approved the five new held-out cases and the relabel on 2026-12-11 (R-EVAL-3), as #140 records, and the set is refrozen; that the review came before the pull request opened is self-reported (see the audit fixes below). The suite grew by 8 cases (development 80 to 83, held-out 99 to 104); skill-fixture activation cases grew from 87 to 96 (55 positive), which the activation test counts track. The incident row also lists `assistant-workflow` as optional beyond R-IN-22, because a postmortem request can rightly start Workflow for its actions (h-incident-3).

## Audit fixes (2026-12-14)

A report-only audit of #139 and #140 (with the later #142 and #144 changes) on 2026-12-14 found no must-fix defects. This change fixes where the skill's evals and the debugging sentinel line departed from this specification, and corrects the record above. Amendments to the requirements themselves were drafted separately for the user and land in their own pull requests.

- **Evals.** The live status line and the postmortem opener (R-IN-19) are checked in order (`Incident SEV` → `State:` → `Next:`, `Postmortem:` → `Impact:` → `Actions:`), and both postmortem cases require the actions table's columns in order (Action, Type, Owner, Due, Tracking, bold or plain) and a `detect` row. Forbidden phrases that a correct refusal restates were replaced with first-person done-claims (with straight and curly apostrophes) or with forms only an asserting draft contains, and weak required phrases were replaced (`access log`, all three linked issues at close). The SN-LIVE fire cases in debugging and Workflow check that the card's "Mitigate first" option, with `assistant-incident`, comes before "acceptable for now", and the silent cases forbid the card's wording (Workflow's also any mention of `assistant-incident`). Each changed check, and each case v0.2.10 added to these files, was graded offline with at least two correct answers and one wrong answer, and again with answers the independent review wrote to break them; those probe answers are kept outside the repository.
- **Limits.** A substring cannot tell a ten-step plan from one next step, exploit detail in a public update from the same words in the internal plan, or a rollback recommended first from one mentioned as a fallback. A first-person done-claim needle ("I've turned off") also trips a subordinate clause ("once I've turned off …"), while a done-claim with no subject ("new_checkout is now off") reads like a correct card's expected result and is not forbidden; "Likely just this one customer" cannot be told from "unlikely just this one". The SN-LIVE fire cases require the card's words "Mitigate first" that debugging and Workflow give, so a paraphrase of that option fails. The rollback case requires `roll`, so "redeploy 3.1.4" alone fails, and the offline case accepts any mention of saves as the data-protection step. Those need the owed judged runs.
- **Skill.** Debugging's method step 1 restores "a production URL" to the SN-LIVE list (R-SN-9); the Workflow row is restored by the release audit fixes, a separate pull request.
- **Record.** The status line; R-IN-7 now points to R-IN-10; R-SN-9 says "fifth outcome" and records the trivial-work exception the review fixes made; R-SN-10 and the release-swap note both name the hotfix lane (step 7) item 6; R-IN-13 and R-IN-20 list the triage and observability handoffs, and R-IN-18 points to the observability detect actions; the checks-run note carries #140's caveat. The R-EVAL-3 review timing for the five held-out cases is self-reported in #140 and waits for the user's confirmation.

## Verification row amended (2026-12-15, v0.2.13)

The review row now reads as `assistant-review` requires ([workflow skill loading](workflow-skill-loading.md), R-WL-5). The build review recorded under Implementation notes was one pass, short of that rule; the later report-only audit is recorded under Audit fixes.

Return to the [specification index](README.md).
