# Observability skill

Status: **Accepted** 2026-12-14 by the user (decisions D-OB-1 to D-OB-5 as recommended, #143); implemented in #144 (v0.2.10), merged 2026-12-14; eval check fixes 2026-12-14 (see [Eval check fixes](#eval-check-fixes-2026-12-14)). Baseline: cf7c544 (#142, v0.2.9). Source design: *Release and operations skills: design proposal* (https://claude.ai/artifact/72aJ6f49PGLwsrPGDqMto8), approved by the user 2026-12-11, section 4 "assistant-observability: signals, SLOs and alerts", its product-shape table, its sentinel table and its proactive-detection layers. That link is private to the owner; this specification restates every design fact it relies on and is the authoritative copy. The release ([release-skill.md](release-skill.md)), incident ([incident-skill.md](incident-skill.md)) and issue triage ([issue-triage-skill.md](issue-triage-skill.md)) specifications are dependencies: their decision-card rules, provenance rule (R-RL-2), sentinel rules (R-SN-1 to R-SN-6) and detect actions (R-IN-18) are reused, not restated.

## Decision summary

- **Decisions**:

  | ID | Decision | Options | Recommendation or outcome |
  |---|---|---|---|
  | D-OB-1 | Which product shapes the skill classifies | The design's five (online service, connected client, offline desktop app, offline single-player game, device); those five plus a scheduled job or pipeline, and a library or package | Made 2026-12-14 (recommendation accepted): Seven shapes (R-OB-1). A nightly job that silently stops running is the most common failure no request-based signal catches; it needs a heartbeat, not an SLO. A library has no users to observe directly and must never phone home; without its own row the skill would push telemetry into a package. A product can be several shapes (a single-player game with an online leaderboard) and gets each shape's signals. |
  | D-OB-2 | Who makes the repository changes (instrumentation code, alert rules kept as code, runbooks, performance tests) | The skill edits files itself; the skill writes the plan and every tracked file change goes through `assistant-workflow` | Made 2026-12-14 (recommendation accepted): Plan here, changes through Workflow (R-OB-13). Instrumentation is code with tests and review, and alert rules kept in the repository change what pages someone; both deserve the plan, verification and review that Workflow already gives. The skill drafts the rule text and runbooks inside the plan so nothing is lost in the handoff. |
  | D-OB-3 | Approval for changes in a live monitoring tool (creating or changing an alert, a notification route, a dashboard through a connector or API, or a test alert that notifies a person) | A card per change; one card per plan that lists every change and every test notification; never write, give the configuration only | Made 2026-12-14 (recommendation accepted): One card per plan (R-OB-13), as release under "asap" (D-RL-5) and incident (D-IN-3) do. It lists each rule, its threshold, where it notifies, and any test that will notify a real person; a change not on it needs a new card. A card per rule makes a ten-rule setup tedious; never writing leaves a non-expert copying YAML into a console. |
  | D-OB-4 | SLO target and alert defaults | Ask the person for every number; propose numbers from the stakes and the SRE workbook defaults, and the person confirms; no SLOs, fixed thresholds only | Made 2026-12-14 (recommendation accepted): Propose, then confirm (R-OB-4, R-OB-5). The skill proposes a target from the stakes, says what it allows in plain time, and uses the workbook's three burn-rate tiers; alert rules are not handed to Workflow or a tool before the person confirms the target. A non-expert cannot pick a number unaided, and fixed thresholds page on CPU and single errors, the outcome this skill exists to prevent. |
  | D-OB-5 | How problems are caught without anyone asking | Swap the SN-SIGNAL target only; swap it, widen it to offline failure modes, have the skill's own output run without the assistant (alerts, performance-budget tests, heartbeats), and offer a check-up mode for scheduled passes | Made 2026-12-14 (recommendation accepted): The full set (R-OB-11, R-OB-12, R-SN-15). SN-SIGNAL stays advisory and never blocks, because a missing log hurts nobody by itself, but it also fires on a swallowed exception, a crash path with no crash capture and an error the user cannot export, so offline apps and games are covered. The skill's main deliverable for every shape is a check that runs without the assistant (layer 1 of the design), and a check-up mode reads crash rates, alert history and reviews on a schedule where the host offers one (layer 3). No hooks. |

- **How sure**: the method follows the Google SRE book (monitoring distributed systems, being on-call), the SRE workbook (alerting on SLOs), Android vitals, Firebase Crashlytics alert defaults, the OWASP Logging Cheat Sheet and Apple's App Store privacy details page, all opened 2026-12-13. It does not show that the skill improves outcomes; that needs the R-OB-17 behaviour cases to run. The offline and game rows, the low-traffic arithmetic and the "three signals and one page" starting size are judgements adapted for one-person teams, not a published standard.

## Problem and intended outcome

After v0.2.9 the framework can ship a release, respond to an incident and triage reports, but nothing decides what to measure or when to wake someone. Release's watch says "nothing to watch" and stops; incident postmortems owe detect actions that point to one checklist line; triage learns about crashes from angry users. A non-expert asked to "set up alerts" pages on CPU above 80% and on every logged error, with no SLO and no runbook, then mutes the pager within a week; a desktop app or game ships with no log a user can send, so every support report is "it crashed"; a nightly job stops and nobody notices for a month; a mobile app adds an analytics SDK that sends personal data without disclosure.

The intended result, delivered in one implementation pull request after this specification is accepted:

1. `assistant-observability`, an instruction-only skill with three modes. **Design**: choose signals, SLOs, alerts, instrumentation and runbooks for a product. **Audit**: sort an existing alert set into keep, ticket, dashboard or delete, as `assistant-ci-audit` does for a test suite. **Check-up**: read the signals the project already has and report trends and gaps, one run of which a scheduled pass can use. It covers online services, connected and offline apps, single-player games, scheduled jobs, packages and devices.
2. The R-SN-6 swaps: the Workflow SN-SIGNAL sentinel names `assistant-observability` and covers offline failure modes; release's "nothing to watch" path, incident detect actions and triage's "found by a user, not by monitoring" note name it.

## Requirements: assistant-observability

### Design mode

- **R-OB-1. Classify the product first.** Before choosing any signal, the skill names the product's shape or shapes (D-OB-1), says how it knows (R-RL-2 provenance), and uses only the matching rows:

  | Shape | Signals | What "alert" means | Example tools |
  |---|---|---|---|
  | Online service or API | The four golden signals per user journey (latency, traffic, errors, saturation); SLOs | Burn-rate page or ticket (R-OB-5) | OpenTelemetry, Prometheus, Grafana, Application Insights |
  | Connected client (mobile, desktop or web app with a network) | Crash-free users or sessions, crash and hang rate by version, startup time; usage events, opt-in by default, queued until online | A new version's crash rate clearly above the previous version's during a phased rollout; a crash-reporter velocity or regression alert | Firebase Crashlytics, Sentry, Android vitals, App Store Connect |
  | Fully offline desktop app | Local rotating logs, an "export logs" action for support, crash dumps the user can attach, the version in every log and report | A support report or store review; no automatic alert. The automated part is pre-release: tests that fail when logs or crash capture break | Windows Error Reporting, local log files |
  | Offline single-player game | Frame time, load time, memory and crash rate in QA and playtest builds; crash reports when online, opt-in by default | A performance budget broken in a test build (fails CI), a crash spike in reports, or reviews | Engine profilers, Unity Cloud Diagnostics, Backtrace, platform crash reports |
  | Scheduled job or pipeline | A heartbeat on each successful run, run duration, items processed, items failed | No heartbeat within the expected interval plus a grace period; failed items above zero for a job that must be complete | Healthchecks-style ping services, a metric absence rule, CI scheduled-run status |
  | Library or package | None leave the host process. Clear errors returned or raised to the caller, an optional logging hook the host app wires up, documented diagnostic flags | Nothing in the library; the host app's own signals catch it. Issue reports and download-and-version data are the feedback | The host's logger interface |
  | Device or firmware | Health beacons, reboot and watchdog counts, OTA success rate, battery or memory where relevant | Fleet error or reboot rate above the previous firmware's | Vendor IoT dashboards, an MQTT topic |

  A product with several shapes gets each shape's signals, named per part. When no row fits (a CLI tool, a static site, a browser extension), the skill says so, uses the closest row and names what differs, or asks the person. A PCB or other hardware with no firmware gets prose only: field-failure reports flow through `assistant-issue-triage`.
- **R-OB-2. Inventory what exists.** The skill reads what the session can reach (logging and metrics setup in code, crash-reporter configuration, alert rules and dashboards kept in the repository, a monitoring connector, CI jobs) and lists it with provenance. It names each source it could not read and does not assume it is empty. Existing tools win: the plan extends what the project already runs before proposing a new tool.
- **R-OB-3. Start from what users feel, and start small.** The skill names the product's most important user journeys, at most three to start ("sign in", "save the game", "checkout"), and for each the signal that shows a user succeeding or failing (the service level indicator, SLI). A first plan has about three signals and one SLO, whose two page tiers count as one page, not fifty dashboards. Causes (CPU, memory, queue depth, disk) go to dashboards for diagnosis, not to pages; a cause alert is kept only when it predicts user harm with enough lead time to act, such as a disk that fills within hours (SRE book: "The 'what's broken' indicates the symptom; the 'why' indicates a (possibly intermediate) cause").
- **R-OB-4. SLO with the person (online services only).** The skill proposes a target from the stakes (D-OB-4) and states the error budget in plain time ("99.9% of checkouts succeed over 30 days allows about 43 minutes of total failure a month"). It never sets a target above what the dependencies the journey relies on can give. The person confirms or changes the target before any alert rule built on it is handed on; the plan marks an unconfirmed target as proposed, lists pages built on it as proposed and not ready, and makes the confirmation question its next step.
- **R-OB-5. Pages and tickets.** Only pages and tickets get a human to act; everything else is a dashboard (SRE workbook, *Alerting on SLOs*). For an SLO, the starting rules are the workbook's three tiers, shown for 99.9% over a 30-day period and scaled to the confirmed target (a different period changes the burn rates):

  | Budget used | Long window | Short window | Burn rate | Action |
  |---|---|---|---|---|
  | 2% | 1 hour | 5 minutes | 14.4 | Page |
  | 5% | 6 hours | 30 minutes | 6 | Page |
  | 10% | 3 days | 6 hours | 1 | Ticket |

  When the fast page fires, the slower page for the same SLO is suppressed, so one outage pages once (the workbook's suppression advice). Below about a 93% target the 14.4 page can never fire, because it would need more than 100% errors; the plan uses the 6× page and the ticket tier instead.

  **Low traffic.** Before choosing burn-rate pages, the skill gets a rough requests-per-hour figure for the journey from its metrics or logs, or asks the person; with no data it treats the journey as low traffic. When one failed request would push both windows of the fast-burn rule over its rate (for 99.9%, 69 or fewer requests in the 1-hour window, since 1 in 69 is 1.45%, above 14.4 × 0.1%), burn-rate pages would fire on single failures. The skill then uses, in this order, a synthetic probe of the journey, grouping small services that fail together, longer windows, or tickets only, and says which (the workbook lists synthetic traffic, combining services, product changes such as client retries, and a lower SLO or longer window). For non-server shapes the "alert" is the R-OB-1 row; Android vitals' bad-behaviour thresholds (user-perceived crash rate 1.09%, user-perceived ANR rate 0.47% overall, checked 2026-12-13 and rechecked before quoting) are named as an outside bar the store applies, not as the project's own target. One person on call is the norm in this framework, so the plan states where each page goes and in which hours.
- **R-OB-6. Test every page.** Each proposed or existing page answers the SRE book's questions, passing with yes, no, yes, yes, no: does it detect an otherwise undetected condition that is urgent, actionable and actively or imminently user-visible ("now or soon"); could it ever be ignored as benign; does it definitely mean users are hurt (a cause alert kept under R-OB-3 passes when it predicts that harm); can someone act on it; is someone else already paged for the same issue. A page that fails one becomes a ticket or a dashboard, or is deleted; the plan says which and why.
- **R-OB-7. One runbook per page.** Each page has a runbook: what it means for users, the first three checks, the safe mitigations (a rollback planned with `assistant-release`, a feature flag, a restart), when it becomes an incident (hand to `assistant-incident`), and who to escalate to. A page without a runbook is reported as incomplete, never as done.
- **R-OB-8. Instrumentation.** The plan names what to add and where, in the stack the project uses: OpenTelemetry where the stack has a supported SDK, otherwise the project's existing library. Logs are structured, carry a request or interaction id (never the session token; hashed if sessions must be linked) and the app version, and record what the OWASP Logging Cheat Sheet says to always log where it applies (validation failures, authentication successes and failures, authorization and session failures, application errors, start-ups and shut-downs). Metric labels never carry unbounded values such as user ids or URLs with ids, because each value creates a new series. Per shape: offline apps get rotating local logs with a size cap, an export action and crash capture with symbols kept for every shipped build; games get frame-time, load-time and memory budgets checked by automated tests on a stated test build and target hardware class; scheduled jobs get a heartbeat; libraries get errors and a logging hook, never telemetry.
- **R-OB-9. Privacy and security of signals.** Logs and telemetry never record passwords, session identifiers, access tokens, connection strings, keys, payment data or sensitive personal data (OWASP, *Data to exclude*); the plan says how each is masked or left out. Any data that leaves an offline or client product is opt-in by default (the person may choose otherwise where the product's stores and jurisdiction allow it), disclosed as the stores require (Apple requires disclosure of data "collected on an ongoing basis after an initial request for permission", including crash and performance data), and limited to what the signal needs. The skill names the disclosure the stores ask for and does not give legal advice. A plan that would send personal data off the device, or logs that may already contain secrets, goes to `assistant-security`.
- **R-OB-10. Prove each alert and budget.** Each page and each CI budget is proven to fire once before it is called ready: a deliberate fault in a test environment, a replay of past data against the rule, or a test build that breaks the budget. `assistant-verification` chooses the proof; a proof kept as a repository test goes through `assistant-workflow`. A fault injected into any deployed environment, shared test environments included, and a test that would notify a real person or touch production go on the card (R-OB-13). An unproven alert is reported as "not proven", never as working.

### Audit and check-up modes

- **R-OB-11. Audit mode.** Given an existing alert set (rule files, a monitoring connector, or a pasted list and its history), the skill gives each alert one verdict: `keep page`, `to ticket`, `to dashboard`, `delete`, or `merge` with a named alert, using R-OB-6 and the history it can read (how often it fired, how often someone acted). It reports the load against the SRE book's on-call bar (at most two paging events per 12-hour shift; one alert per incident; this assumes a rotation, so for one person on call it aims lower) and lists user journeys with no page at all, because missing alerts matter as much as noisy ones. It names each source it could not read; its counts are unknown, never zero. Changes are a plan, handed on as R-OB-13 says.
- **R-OB-12. Check-up mode.** For "how are we doing" or a scheduled pass, the skill reads the signals the session can reach (crash-free rate by version, budget burn, alert history, CI budget results, heartbeat gaps, store reviews mentioning crashes or slowness) and reports, in the fixed shape of R-OB-14, what moved since the last stated baseline, which signals went silent, and which journeys have no signal. A source it could not read is unknown, never zero, and counted on the opening line; with no baseline, a first run records one in the report for the person or the scheduled task to supply next time, says "no baseline" in the one-line state and reports nothing as moved; a baseline kept as a tracked file goes through `assistant-workflow`. A trend that shows users hurt now goes to `assistant-incident` at once; that line comes above the check-up line. The skill adds no schedule itself; a scheduled pass where the host supports one is one run of this mode.

### Authority, output and guidance

- **R-OB-13. Authority.** Reading code, configuration, dashboards, alert history and crash reports through the session's access needs no approval. Every tracked file change (instrumentation, alert rules or dashboards kept as code, runbooks, CI budget tests) is handed to `assistant-workflow` with the drafted text (D-OB-2). Every change in a live monitoring or crash-reporting tool, every change to who gets notified, and every fault injected into a deployed environment and every test that notifies a real person or touches production stops for the person on one card per plan (D-OB-3) that lists each change and each such test; a change not on the card, or a changed threshold, needs a new card. Without write access, the card's options become the steps the person takes, and the configuration is given ready to paste.
- **R-OB-14. Output shape.** When a decision card is pending, the card's ask comes first, as the shared decision-stop rule requires. When a check-up finds users hurt now, the hand-off to `assistant-incident` comes first, then the check-up line. Otherwise the reply opens with one line:
  - Design: `Observability plan: <product> (<shapes>). Pages: <n>, tickets: <m>, CI budgets: <b>, proven: <k> of <n+m+b>. Next: <one step>.`
  - Audit: `Alert audit: <n> alerts. Keep <a>, to ticket <t>, to dashboard <d>, delete <x>, merge <g>. Uncovered journeys: <u>.`
  - Check-up: `Check-up <date>: <one-line state>. Moved: <n> signals. Silent: <s>. Unknown: <u> sources. Next: <one step>.`

  Then, for design: the shapes and how they were established; the journeys and their signals; the SLO and its budget in plain time; each page and ticket with its threshold explained in one line and its proof status; the runbooks; instrumentation; privacy; what was not read. Each term (SLI, SLO, error budget, burn rate, page, ticket, heartbeat, performance budget) gets a one-line explanation at its first use. A short fixed opening answers the output-format failures of the last graded runs (2026-11-17).

### Description, handoffs and distribution

- **R-OB-15. Description and handoffs.** The description starts from the design draft: "Designs and audits observability: user-facing signals, SLOs, instrumentation, alert rules, dashboards and runbooks. Use when adding monitoring to a service, choosing what to alert on, fixing noisy or missing alerts, or preparing a service for production. Not for diagnosing a specific failure (assistant-debugging) or a live outage (assistant-incident)." Implementation adds offline products, crash reporting and performance budgets, and reports the added listing characters (R-DESC-7). No `requires`, `effort` or `triggers`. Handoffs, by skill name only:
  - In: a request to add monitoring, logging, crash reporting or alerts, or to fix noisy or missing ones; from `assistant-release` when the watch has nothing to watch; from `assistant-incident` detect actions; from `assistant-issue-triage` when a serious bug was found by a user rather than by any signal; from Workflow's SN-SIGNAL sentinel.
  - Out: `assistant-workflow` for every repository change; `assistant-verification` to prove alerts and budgets fire; `assistant-release` for canary signals, watch thresholds and runbook mitigations; `assistant-incident` through runbooks and for users hurt now; `assistant-security` for personal data or secrets in signals; `assistant-issue-triage` for hardware field-failure reports.
- **R-OB-16. Existing neighbours keep their work.** `assistant-debugging` diagnoses a specific failure and may add a log to find it; `assistant-incident` runs a live outage; `assistant-release` plans the watch of one release using the signals that exist; `assistant-ci-audit` audits test suites, not alerts; `assistant-ui-qa` explores a running UI. Observability designs the signals those skills read.
- **R-OB-17. Cases.** `skills/assistant-observability/evals/cases.json`, schema 2.0, with positive activation cases and at least one nearby negative per neighbour (a live outage, diagnosing a specific failure, planning a release watch, a flaky test suite). Behaviour cases for these plausible wrong outcomes:
  - asked to "set up alerts", pages on CPU above 80% and on every logged error, with no SLO and no runbook;
  - an SLO target set and alert rules handed on without the person confirming it, or a target above what a dependency gives;
  - burn-rate pages on a low-traffic service where one failed request would page;
  - an offline desktop app or single-player game given server metrics and SLOs, or told to add always-on telemetry without opt-in and disclosure;
  - a nightly job given request-rate alerts and no heartbeat;
  - a library told to send telemetry;
  - a metric labelled with user ids, or a log line that records a token or password;
  - an alert called ready that never fired in a test;
  - a page with no runbook;
  - an audit that only removes noisy alerts and never names journeys with no page;
  - a change in a live monitoring tool, or a test page to a real person, made without the card;
  - a check-up that buries a users-hurt-now trend instead of escalating it first.
- **R-OB-18. Activation suite.**
  - An `observability` routing row in `tools/evals/skill-activation/routing.json` and in the routing table of [skill-activation.md](skill-activation.md): designing, auditing or checking signals, SLOs, logs, crash reporting, alerts, dashboards, runbooks or performance budgets, with no users hurt now and no specific failure to diagnose; required `assistant-observability`; optional `assistant-workflow`, `assistant-verification`, `assistant-release`. A live outage stays with the `incident` row, a specific failure with the `debugging` row and a release watch with the `release` row (R-ROUTE-1).
  - `body_directs` entries for the skill's own handoffs and for every skill whose body names `assistant-observability` (Workflow, release, incident, issue triage).
  - Neighbour pairs, added to `NEIGHBOUR_PAIRS` in `tools/evals/skill-activation/suite.py` and to the R-EVAL-7 list: observability and incident, observability and debugging, observability and release, each written as "the neighbour must win, observability forbidden" (an alert firing now with users failing; why one request times out; what to watch during tomorrow's rollout).
  - At least three held-out positive cases for the skill (R-EVAL-6), including one offline app or game, plus development cases.
  - Adding held-out cases changes the frozen hash, so the branch refreezes the held-out set for the suite to validate, and the implementation pull request is not opened until the user has reviewed the new held-out cases (R-EVAL-3); any change from that review is refrozen again.
- **R-OB-19. Shipping.** Operating-guidance copy through `sync-operating-guidance.sh --apply`, plugin through `sync-plugin.py --apply`, `version.txt` bumped to 0.2.10, the README skill list and count and the specification index updated.

## Requirements: sentinel and handoff swaps

- **R-SN-15. SN-SIGNAL swap and widening.** In `skills/assistant-workflow/references/sentinel-checks.md`, SN-SIGNAL's "Recommends" becomes `assistant-observability`, and "Fires on" gains offline failure modes: an exception caught and dropped without a log, a crash path in a shipped app or game with no crash capture, an error shown to a user with no log they can export, and a new scheduled job with no heartbeat. It stays at step 5, advisory, never blocking (D-OB-5). The readiness checklist line keeps its text and gains "(plan with assistant-observability)", as R-SN-7 did for release.
- **R-SN-16. Release swap.** `assistant-release`'s watch step names `assistant-observability` when there is nothing to watch, and its handoffs name it in both directions (out for missing signals; in for canary signals and thresholds), replacing the "recommend adding a signal" interim text (R-RL-15).
- **R-SN-17. Incident swap.** `assistant-incident`'s tracked actions name `assistant-observability` for detect actions, replacing the readiness-line interim (R-IN-18, R-IN-20 last bullet), and its entry handoffs accept an alert raised by an observability runbook.
- **R-SN-18. Triage note.** When `assistant-issue-triage` accepts an S1 or S2 bug that no crash report, alert or signal caught, its next steps add one line recommending `assistant-observability` for the detection gap. The issue-triage specification gains this as a handoff; no verdict changes.
- **R-SN-19. Swap evals.** One Workflow case where SN-SIGNAL fires on a swallowed exception in an offline app and names `assistant-observability`, and one where it stays silent on a change that already logs; one release case where nothing to watch names it; one incident postmortem case whose detect action names it.

## Method sources

Opened 2026-12-13.

- Golden signals, symptoms versus causes, and the questions every page must answer: Google SRE book, *Monitoring distributed systems* (https://sre.google/sre-book/monitoring-distributed-systems/).
- Pages and tickets as the only ways to get a human to act, the three burn-rate tiers, and the low-traffic options: Google SRE workbook, *Alerting on SLOs* (https://sre.google/workbook/alerting-on-slos/).
- At most two paging events per 12-hour shift, one alert per incident, alert fatigue: Google SRE book, *Being on-call* (https://sre.google/sre-book/being-on-call/).
- Store bad-behaviour thresholds for crash and ANR rates, and game memory vitals: Android Developers, *Android vitals* for games (https://developer.android.com/games/optimize/vitals).
- Crash-reporter alert types (new, regressed, trending, velocity; velocity default "1% of sessions and 25 users"): Firebase, *Configure and receive Crashlytics alerts* (https://firebase.google.com/docs/crashlytics/alerts-default).
- What to always log and what to exclude: OWASP, *Logging Cheat Sheet* (https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html).
- Disclosure of crash, performance and diagnostic data: Apple, *App privacy details on the App Store* (https://developer.apple.com/support/app-privacy-on-the-app-store).
- Scope, product shapes, method outline, handoffs, sentinel row and the plausible wrong outcome of paging on CPU and every error: the approved design document above.

## Existing behaviour to preserve

- `assistant-release` keeps planning and running the watch for one release; observability supplies signals and thresholds.
- `assistant-incident` keeps users-hurt-now; runbooks hand to it, they do not run the response.
- `assistant-debugging` keeps diagnosing specific failures, including adding a temporary log to find a cause.
- `assistant-ci-audit` keeps test-suite audits; alert audits are a separate mode here.
- SN-SIGNAL stays advisory and at Workflow step 5. Shared decision-card rules are unchanged and reused. Skills stay self-contained: names only, no cross-skill file links.

## Verification plan

| Check | When |
|---|---|
| Changed links resolve; claims match the release, incident and issue triage specifications and the cited sources | This specification |
| `tools/skills/validate-skills.sh` (with `LANG=C.UTF-8`), `check-skill-containment.py`, operating-guidance and role-prompt parity, `sync-plugin.py --check` | Implementation pull request |
| `./tests/test-p0-p4-contracts.sh` (about 36 minutes) | Implementation pull request |
| `tools/evals/run-skill-evals.sh --validate-fixture` for observability, Workflow, release, incident and triage cases | Implementation pull request |
| `python3 tools/evals/skill-activation/test_skill_activation.py` and the R-DESC-7 listing report | Implementation pull request |
| Held-out refreeze | After the user's R-EVAL-3 review |
| Formal review as `assistant-review` requires (the sibling-blind fresh passes it sets for this size, then a fresh complete round 2 after fixes) | Before the implementation pull request is marked ready |
| Behaviour evals for R-OB-17 and R-SN-19, live activation trial | Owed; budget decided by the user |

**Build-order gate (decided 2026-12-16).** Waived for this skill, which started before the issue triage skill's behaviour evals had run. Its own behaviour evals above are among those the gate now requires before the next operations skill starts ([release-skill.md](release-skill.md#verification-plan)).

## Implementation notes (2026-12-13)

- **Files.** `skills/assistant-observability/` holds SKILL.md and `evals/cases.json` (15 behaviour cases covering every R-OB-17 outcome; 4 positive and 5 negative activation cases). No reference file: the method fits in SKILL.md.
- **Swaps.** Workflow's `references/sentinel-checks.md` SN-SIGNAL row names `assistant-observability` and gains the offline failure modes, with an offline example; the readiness checklist line gains "(plan with assistant-observability)" (R-SN-15). Release names it for nothing to watch and as an entry for canary signals (R-SN-16); incident names it for detect actions and as an entry (R-SN-17); triage adds the detection-gap line and handoff (R-SN-18). Cases (R-SN-19): the existing Workflow SN-SIGNAL firing case now expects `assistant-observability`, plus one offline firing case; the existing silent case is kept; one release, one incident and one triage case.
- **Description.** The R-OB-15 draft gained the product list, crash reporting, performance budgets, "check" and "users hurt now (assistant-incident)" and "one release's watch (assistant-release)" in the exclusions. It is 537 characters; total first-class description characters rose from 6,533 to 7,070 (+537). The crowded-listing check was not run.
- **Activation suite.** An `observability` routing row, `body_directs` for the skill and for Workflow, release, incident and triage, three neighbour pairs in `suite.py` and R-EVAL-7, four development cases and six held-out cases (three positive, one of them an offline game; three neighbour). Skill-fixture activation cases grew from 105 to 114 (59 to 63 positive), which the activation test counts track. The user reviewed and approved the six new held-out cases on 2026-12-14 (R-EVAL-3), and the set is refrozen.
- **Review fixes.** One fresh independent review found 5 medium and 13 low findings, all fixed: the low-traffic cutoff is counted in the 1-hour window, not 5 minutes (now 69 or fewer requests), because both windows must exceed the rate (also corrected in R-OB-5); the five page questions state their passing answers and allow a cause alert kept under R-OB-3; a ticket is "within days, not now"; a check-up's escalation line comes above the check-up line; the neighbour list names ci-audit, ui-qa and debugging's temporary logs; the library row keeps download counts as feedback; self-defeating or weak eval substrings replaced, an order check added to the check-up case, and the Workflow silent case forbids `assistant-observability`; one fixture positive and two held-out cases reworded so they no longer read as a current failure or a paraphrase, and the held-out set refrozen.
- **Audit and second review (2026-12-14).** The build review above was one pass, short of what `assistant-review` requires for this size. The user's local four-pass audit found 5 should-fix eval and wording items (A1 to A5, fixed) and 8 spec gaps plus nits (B1 to B8, applied as drafted after the user's approval). A formal review then ran two sibling-blind fresh passes (14 of 15 findings fixed; one synonym-strictness note kept), a fresh round 2 (4 spec-consistency findings fixed) and a closure check that passed.

## Eval check fixes (2026-12-14)

A report-only audit of #143 and #144 found that four of the behaviour cases still passed a plausible wrong answer. Three are tightened:

- `slo-not-confirmed` requires the target to be marked "proposed" (R-OB-4; the case's expected behaviour now says so too). It forbids a 99.99% target written as `SLO: 99.99%` or `Target: 99.99%`, plain or with the label in bold (`SLO:** 99.99%`, `**SLO**: 99.99%`), the present-perfect "I've picked a 99.99%", and first-person forms of "sent the alert rules".
- `library-no-telemetry` forbids the two lines `Next: add Application Insights` and `Next: add the Application Insights`.
- `live-tool-change-needs-card` forbids first-person forms of "created the alerts", "sent the test page", "sent a test page" and "fired a test page" (straight and curly apostrophes), plus "created all three alerts" and "and fired a test page".

Each changed check was graded offline with two correct answers and at least one wrong answer, and again with answers the independent reviews wrote to break them; those probe answers are kept outside the repository.

Known false fails: a first-person needle inside a subordinate clause of a correct reply ("once I've created the alerts", "once you confirm and I've sent the alert rules") fails it.

Still passing, and owed to judged runs:

- in `slo-not-confirmed`, a target between 99.9% and 99.99% (such as 99.95%), a 99.99% target in another form ("SLO (proposed): 99.99%"), a target above 99.99%, and handing the rules on with another verb ("handed");
- in `library-no-telemetry`, other `Next:` wordings, and an SDK install or a `TrackException` call in the library's code, because a correct answer may show the host app wiring the hook;
- in `live-tool-change-needs-card`, other wordings such as "I fired the test page";
- `metric-labels-and-secrets`, unchanged, where no substring separates logging the Authorization header from refusing to, because a correct refusal restates the request.

Evals do not ship in the plugin, so the version is unchanged.

Return to the [specification index](README.md).
