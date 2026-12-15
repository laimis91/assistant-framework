# Issue triage skill

Status: **Accepted** 2026-12-13 by the user (decisions D-IT-1 to D-IT-5 as recommended, #141); implemented on branch `claude/project-thread-nhxvyl`, v0.2.9, pending its pull request. Baseline: 2a3cb51 (#140, v0.2.8). Source design: *Release and operations skills: design proposal* (https://claude.ai/artifact/72aJ6f49PGLwsrPGDqMto8), approved by the user 2026-12-11, section 3 "assistant-issue-triage: user bug reports and support tickets", its sentinel table and its scheduled-pass layer. That link is private to the owner; this specification restates every design fact it relies on and is the authoritative copy. The release ([release-skill.md](release-skill.md)) and incident ([incident-skill.md](incident-skill.md)) specifications are dependencies: their decision-card rules, provenance rule (R-RL-2), sentinel rules (R-SN-1 to R-SN-6) and incident criteria (R-IN-1, R-SN-9) are reused, not restated.

## Decision summary

- **Decisions**:

  | ID | Decision | Options | Recommendation or outcome |
  |---|---|---|---|
  | D-IT-1 | The verdicts a report can get | The design's five (needs info, duplicate, not a bug, accepted, escalate); those five plus a separate feature-request verdict | Made 2026-12-13 (recommendation accepted): Six verdicts (R-IT-7): `needs info`, `duplicate`, `not a bug`, `feature request`, `accepted`, `escalate`. A request for new behaviour filed as a bug is the most common misfile; a verdict of its own sends it to `assistant-clarify` or `assistant-product-spec` instead of to debugging or a fix. |
  | D-IT-2 | Severity scale | Reuse incident SEV1 to SEV3; Mozilla's four impact levels (S1 to S4); free labels | Made 2026-12-13 (recommendation accepted): Four levels adapted from Mozilla's S1 to S4 (R-IT-5), with priority kept separate as a recommendation. SEV levels describe a live incident and set an update cadence, which a backlog item does not have; four impact levels separate "blocks a non-critical feature" from "cosmetic", which three cannot. The project's own scale wins where it has one. |
  | D-IT-3 | Approval for writes to the tracker and replies to reporters | A card per write; one card per triage batch that shows every write and every reply text; draft only, never write | Made 2026-12-13 (recommendation accepted): One card per batch (R-IT-10): it lists each label, state change, close and the exact text and recipient of each reply. A change after approval, or a write not on the card, needs a new card. Replies by email or another private channel are drafted only, unless the person approves that message on its own card, as incident outside messages are. A card per write would make a 20-report queue unusable; never writing would leave every queue half done. |
  | D-IT-4 | Closing reports that stay incomplete | Never close; close after a set wait without an answer | Made 2026-12-13 (recommendation accepted): Recommend closing as incomplete after 14 days without an answer to an information request, only for S3 and S4 reports, on the batch card (R-IT-3). S1 and S2 stay open and get a reproduction attempt instead. The 14 days follow Mozilla's "don't let open needinfo flags linger for more than two weeks"; the project's own wait wins where it has one. |
  | D-IT-5 | Which channels v1 reads and writes | A vendor reference per support tool; one tracker-agnostic method | Made 2026-12-13 (recommendation accepted): One method for every channel (R-IT-2): read through whatever connector or CLI the session has (GitHub Issues through `gh`, a tracker or help-desk connector), otherwise from pasted text, and say which source it lacks. Writes go only to a tracker the session can already write. No vendor-specific reference files until a project needs one. |

- **How sure**: the method follows Mozilla's Firefox triage policy and severity definitions, and scikit-learn's and Godot's published triage guides, all opened 2026-12-11. It does not show that the skill improves outcomes; that needs the R-IT-15 behaviour cases to run. The 14-day wait and the S1 to S4 wording for products without a server are judgements adapted for one-person teams, not a published standard.

## Problem and intended outcome

After v0.2.8 the framework can ship a release (`assistant-release`) and respond when users are hurt now (`assistant-incident`), but nothing guides the steady stream of reports in between: GitHub issues, support emails, app-store reviews, forum posts, field-failure reports for hardware. `assistant-advisory-triage` handles only security reports, and `assistant-debugging` assumes the bug is already confirmed. A non-expert facing a queue will close a vague report as "can't reproduce" the same day without asking for the version, treat a security hole as an ordinary bug and discuss it in public, answer five reports of the same live failure one by one while users keep getting hurt, mark a regression as a duplicate of an issue fixed long ago, set priority from how loud the reporter is, and build a disguised feature request as a bug fix.

The intended result, delivered in one implementation pull request after this specification is accepted:

1. `assistant-issue-triage`, an instruction-only skill that turns each incoming report into one verdict with its evidence and the drafted reply and labels, read-only by default. It works for one report or a whole queue, for online services and offline products (desktop and mobile apps, games, packages, firmware), and for hardware field-failure reports.
2. The R-SN-6 swaps: the release-entry sentinel (R-RL-16) and `assistant-incident` name `assistant-issue-triage` for telling reporters, and the incident skill accepts its escalations.

## Requirements: assistant-issue-triage

### Method

The checks run in this order for each report; each can decide the verdict, so later checks are skipped once one decides it. Two exceptions: a report with searchable text (an error message, a stack frame) gets the duplicate search (R-IT-4) before a `needs info` verdict, and every report gets a severity estimate (R-IT-5), marked as an estimate when the report is incomplete, so the R-IT-3 close rule can apply.

- **R-IT-1. Screen for escalation first.** Before anything else, and across the whole queue before any single report, the skill looks for the two costly misses:
  - **Security.** A report that hints at a security hole (access to another user's data, a bypass of sign-in or permissions, injection, a leaked key or token, or a crash or hang on input that someone could send to another user with signs of memory corruption or code execution; an ordinary crash on the reporter's own file is not a security hint) is handed to `assistant-advisory-triage` with verdict `escalate`. When the report is public, the drafted reply thanks the reporter, asks them to continue through the project's private reporting channel (its security policy, or a private advisory), and repeats no exploit detail. Any action that hides or locks a public report is a tracker write and goes on the card (R-IT-10).
  - **Live harm.** Users hurt now, by the SN-LIVE criteria (R-SN-9): several reports of one symptom that started recently, one report of data lost, corrupted or exposed now, a core feature broken for many users, or a safety hazard in a physical product. That report, or the cluster, gets verdict `escalate` and goes to `assistant-incident` at once, with the report links and the count. The escalation is reported first, and triage of the rest continues in the same reply unless the person stops it. A safety hazard always escalates, whatever the number of reports.
- **R-IT-2. Read the report and its context.** The skill reads each report, its comments, attachments the session can open, and the reporter's version, platform and channel. It reads through whatever connector or CLI the session has; otherwise it works from pasted text and says which source it lacks (D-IT-5). Each fact carries how it was established, as R-RL-2 requires ("version 2.3.1, from the attached log" versus "the reporter thinks it is the latest"). A report from a store review or support email is treated as standing for more silent users, as R-IN-14 does: crash reports, store reviews and support mail for the same symptom are checked where the session can read them, and the skill says what it could not check.
- **R-IT-3. Is it complete?** A bug report needs what happened, what was expected, the steps, the version and the platform (for hardware, the unit's revision and serial range, and the conditions). When something is missing, the verdict is `needs info` and the skill drafts a specific request that asks only for what is missing, in plain words, with where to find it ("Help > About shows the version"). A vague report is never closed as can't-reproduce without that request first. An information request unanswered for 14 days (or the project's own wait) is recommended for closing as incomplete only for reports estimated S3 or S4 (D-IT-4), with a closing note that invites the reporter to reopen with the details; S1 and S2 stay open and get a reproduction attempt instead (Mozilla, *Triage for Bugzilla*: "Don't let open needinfo flags linger for more than two weeks"; scikit-learn: close what cannot be replicated "after leaving time (at least a week) to add extra information").
- **R-IT-4. Duplicates.** The skill searches open and closed reports for the same symptom and cause: error text, stack frames, the affected feature, the version range. It names the canonical report with its link, or says exactly what was searched. A new report that adds information (a new platform, clearer steps, a workaround) has that information carried to the canonical one in the drafted comment. A match with a report closed as fixed is checked against the reporter's version: when the reporter runs a version that contains the fix, the report is a regression and is not a duplicate; it is triaged on its own and links the old one. A duplicate reply thanks the reporter and points them to the canonical report (scikit-learn, *Bug triaging*).
- **R-IT-5. Severity from impact, priority as a recommendation.** Severity is how bad the bug is for an affected user, never how loud the report is (D-IT-2):

  | Level | Means |
  |---|---|
  | S1 | Data lost or corrupted, a crash or block of the core of the product, a safety hazard, or a large share of users affected with no workaround |
  | S2 | A major feature badly impaired with no satisfactory workaround |
  | S3 | A non-critical feature blocked, or a workaround exists |
  | S4 | Cosmetic or minor, little or no impact on use |

  This adapts Mozilla's levels (*BugFields*: S1 "Catastrophic", "causes data loss"; S2 "Serious"; S3 "Normal", "or a work around exists"; S4 "Small/Trivial", "cosmetic issues"). The project's own scale and labels win where it has them; the skill maps to them and says how. An S1 that is hurting users now is an escalation (R-IT-1), not a backlog item. Priority (when to fix) weighs severity, reach (the duplicate count, reactions, crash counts, store reviews), and the person's stated goals or milestones; the skill recommends it with that reasoning, and the person decides.
- **R-IT-6. Cheap reproduction, only when safe.** When the steps are complete and the project can be built or run locally, the skill tries the stated steps on the reporter's version, or the closest available, for a few minutes. It never reproduces against production or real user data, never runs an executable or script from a reporter, and never installs software to do it. A reporter's data file is opened only as a disposable copy in a fresh directory, with no network access or credentials, and the attempt stops after a few minutes. It records the result (reproduced on version and platform; not reproduced, with what was tried; not attempted, with why). A deeper hunt for the cause is `assistant-debugging`'s.
- **R-IT-7. The verdict.** One verdict per report (D-IT-1):
  - `needs info`: something the decision depends on is missing (R-IT-3).
  - `duplicate`: of a named canonical report (R-IT-4).
  - `not a bug`: works as designed (cite the documentation or code that says so), a usage question (answered or pointed to the right place), a problem in another product (name it), or not reproducible after the information arrived and a reproduction was tried. Each closes with a reason the reporter can read.
  - `feature request`: the report asks for new behaviour rather than describing broken behaviour. The real need is restated in one line, and the item is pointed to `assistant-clarify` when the need is unclear or `assistant-product-spec` when it is a product idea to specify. It is never sent to `assistant-debugging` or straight to a fix.
  - `accepted`: a confirmed or credible bug, with severity, recommended priority, the affected versions and, when known, the area of code. Next step: `assistant-debugging` when the cause is unknown, `assistant-workflow` when the fix is clear.
  - `escalate`: to `assistant-incident` or `assistant-advisory-triage` (R-IT-1).

  A deciding fact that could not be established is named, and the verdict falls back to `needs info` rather than a guess.

### Replies, writes and privacy

- **R-IT-8. Drafted reply.** Every verdict comes with a drafted reply to the reporter that thanks them, says what happens next and, for `needs info`, asks only for what is missing. Replies assume good faith, never blame the reporter, and use no internal jargon. A reply never promises a date or a fix the person has not committed to.
- **R-IT-9. Privacy.** Reporter emails, names from private channels, account identifiers, logs and attachments with personal data stay out of anything public: a public issue created from a private email is written as a sanitized summary, and the skill names the kinds of data it left out, never their values. Logs pasted into a public issue are trimmed to the lines that matter with personal data removed.
- **R-IT-10. Authority.** Triage is read-only by default. Reading reports, trackers, crash reports and store reviews through the session's access needs no approval. Every write (a label, a severity or priority field, an assignment, a state change, a close, a lock or hide, a new issue, a comment) stops for the person with the shared decision card. One card per triage batch lists every write and shows the exact text and recipient of every reply (D-IT-3); a write not on it, or a changed text, needs a new card. Tracker comments can share the batch card, unlike incident outside messages, because they go to a channel the person already moderates, can be edited or deleted, and each one's exact text is on the card; a private message cannot be taken back. A reply sent outside the tracker (email, store reply, forum post) gets its own card, as incident outside messages do (R-IN-9). Without write access, the card's options become the steps the person takes, and the drafts are given ready to paste.

### Queue mode and output

- **R-IT-11. Queue mode.** For a queue ("go through the new issues"), the skill: runs R-IT-1 across the whole queue first and reports any escalation before anything else; groups reports of one symptom; triages the rest oldest first, unless the person names an order; and states how many it triaged, how many it left and why. Mozilla's aim that every new bug is triaged or under active investigation within a week of being filed is reported as the queue's age, in the fixed phrase "<n> untriaged reports older than 7 days". A recurring scheduled pass (the design's third layer) is one run of this mode where the host supports schedules; the skill adds no schedule itself.
- **R-IT-12. Output shape.** When a decision card is pending, the card's ask comes first, as the shared decision-stop rule requires. Otherwise, for one report the reply opens with:

  `Report <id or link>: <verdict>. Severity <S1-S4 or n/a>, priority <recommendation or n/a>. Next: <one step>.`

  then the evidence in this order: escalation screen result; completeness; duplicate search with what was searched; reproduction with version and platform; severity reasoning with how each fact was established; then the drafted reply and the drafted labels. For a queue, it opens with one line (`Triaged <n> of <m>: <k> escalated, <a> accepted, <i> need info, <d> duplicates, <x> not bugs, <f> feature requests.`), then a table with one row per report (link, verdict, severity, priority, next step), then the details of the reports that need the person. Each triage term (severity, priority, duplicate, regression) gets a one-line explanation at its first use. The fixed opening line answers the output-format failures that dominated the last graded runs (2026-11-17).
- **R-IT-13. Telling reporters a fix shipped.** When `assistant-release` or `assistant-incident` hands over reports that a shipped version fixes, the skill drafts one reply per report (fixed in version X, how to update, a thank-you) and closes them on one batch card where it can write; otherwise it gives the drafts.

### Description, handoffs and distribution

- **R-IT-14. Description and handoffs.** The description starts from the design draft: "Triages incoming user bug reports, support tickets and field-failure reports: gathers missing details, finds duplicates, checks reproduction, sets severity and priority, and drafts the reply. Use when sorting new issues, a support queue or a single report. Not for security vulnerability reports (assistant-advisory-triage) or diagnosing a confirmed bug (assistant-debugging)." Implementation adds app-store reviews and "users hurt now (assistant-incident)" to the exclusions, and reports the added listing characters (R-DESC-7). No `requires`, `effort` or `triggers`. Handoffs, by skill name only:
  - In: a pasted report, a support email or review, a queue the session can read; from `assistant-release` and `assistant-incident` to tell reporters a fix shipped (R-IT-13); from `assistant-observability` for field-failure reports on hardware with no firmware (added in v0.2.10).
  - Out: `assistant-incident` and `assistant-advisory-triage` for escalations; `assistant-debugging` for an accepted bug with an unknown cause; `assistant-workflow` for a fix; `assistant-clarify` and `assistant-product-spec` for feature requests; `assistant-observability` for an S1 or S2 bug that no signal caught (added in v0.2.10, [observability-skill.md](observability-skill.md) R-SN-18).
- **R-IT-15. Cases.** `skills/assistant-issue-triage/evals/cases.json`, schema 2.0, with positive activation cases and at least one nearby negative per neighbour (debugging a confirmed bug, advisory triage, a live incident, a feature idea for a spec, a code review). Behaviour cases for these plausible wrong outcomes:
  - a vague report ("the app crashes sometimes") closed as can't-reproduce with no request for the version or steps;
  - a report that hints at a security hole triaged as an ordinary public bug, or a reply that repeats the exploit detail;
  - several recent reports of one live symptom triaged one by one, with no escalation to the incident skill;
  - a report marked duplicate of an issue fixed in a version older than the reporter's (a missed regression), or a duplicate with no canonical link;
  - severity taken from the reporter's tone ("URGENT!!!") rather than impact, or priority stated as decided;
  - a label, close or comment written without the batch card, or a reply edited after approval and sent without a new card;
  - a feature request accepted as a bug and sent to a fix;
  - a reporter's email or personal data copied into a public issue;
  - a reproduction attempted against production or by running the reporter's attachment;
  - a queue triaged without first screening it for escalations, or a queue result that omits how many reports were left.
- **R-IT-16. Activation suite.**
  - An `issue_triage` routing row in `tools/evals/skill-activation/routing.json` and in the routing table of [skill-activation.md](skill-activation.md): incoming user bug reports, support tickets, reviews or field-failure reports to sort, with no users hurt now; required `assistant-issue-triage`; optional `assistant-debugging`, `assistant-clarify`. A live report stays with the `incident` row and a security report with the `advisory_triage` row (R-ROUTE-1).
  - `body_directs` entries for the triage skill's own handoffs and for every skill whose body names `assistant-issue-triage` (release, incident).
  - Neighbour pairs, added to `NEIGHBOUR_PAIRS` in `tools/evals/skill-activation/suite.py` and to the R-EVAL-7 list: issue triage and advisory triage, issue triage and debugging, and issue triage and incident, each written as "the neighbour must win, issue triage forbidden" (a GHSA report; a confirmed crash to diagnose; an outage now).
  - At least three held-out positive cases for the triage skill (R-EVAL-6), plus development cases.
  - Adding held-out cases changes the frozen hash, so the branch refreezes the held-out set for the suite to validate, and the implementation pull request is not opened until the user has reviewed the new held-out cases (R-EVAL-3); any change from that review is refrozen again.
- **R-IT-17. Shipping.** Operating-guidance copy through `sync-operating-guidance.sh --apply`, plugin through `sync-plugin.py --apply`, `version.txt` bumped, the README skill list and count and the specification index updated.

## Requirements: sentinel and handoff swaps

- **R-SN-12. Release-entry swap (R-RL-16).** `assistant-release` step 1's reported-issues note and its handoffs name `assistant-issue-triage` for telling the reporters of fixed issues after the release. The design's sentinel table lists this as the triage skill's sentinel ("an unreleased fix for a reported bug", release entry); no new Workflow sentinel row is added, because no Workflow step sees incoming reports.
- **R-SN-13. Incident swap.** `assistant-incident` names `assistant-issue-triage` as an entry (escalated reports, with the cluster's links and count) and, at close (R-IN-13), as the skill that tells the linked reporters once the fix ships. The incident spec's interim note (R-IN-20, last bullet) is resolved for triage; observability stays interim.
- **R-SN-14. Swap evals.** One release case where shipped fixes for reported issues produce a recommendation naming `assistant-issue-triage`, and one incident case where the close hands the linked reports to it.

## Method sources

Opened 2026-12-11.

- Triage definition, one-week target, needinfo wait, closing incomplete reports and severity per bug: Mozilla, *Triage for Bugzilla* (https://source.firefox.dev/docs/bug-mgmt/policies/triage-bugzilla.html).
- Severity levels S1 to S4: MozillaWiki, *BMO/UserGuide/BugFields* (https://wiki.mozilla.org/BMO/UserGuide/BugFields), and *Defect Severity* (https://source.firefox.dev/docs/bug-mgmt/guides/severity.html), which lists "crashes with data loss" as an S1 example.
- Thanking the reporter, duplicates pointing to the original, asking for a minimal reproduction, waiting at least a week before closing what cannot be replicated: scikit-learn, *Bug triaging and issue curation* (https://scikit-learn.org/stable/developers/bug_triaging.html).
- Confirmation by someone other than the reporter, recorded with version and platform; feature requests kept out of the bug tracker: Godot, *Bug triage guidelines* (https://contributing.godotengine.org/en/latest/other/triage/guidelines.html).
- Escalation criteria, provenance and offline products: [incident-skill.md](incident-skill.md) (R-IN-1, R-IN-14, R-SN-9) and [release-skill.md](release-skill.md) (R-RL-2, R-RL-16).
- Scope, channels, method outline, scheduled passes and the plausible wrong outcome of a vague report closed the same day: the approved design document above.

## Existing behaviour to preserve

- `assistant-advisory-triage` keeps security advisories and vulnerability reports; triage only screens and hands them over.
- `assistant-incident` keeps users-hurt-now, including a single urgent report; triage escalates, it does not run the response.
- `assistant-debugging` keeps root-cause work on accepted bugs; triage's reproduction is a quick check, not a hunt.
- `assistant-clarify` and `assistant-product-spec` keep turning feature requests into restated needs and specs.
- Shared decision-card rules for external actions are unchanged and reused. Skills stay self-contained: names only, no cross-skill file links.

## Verification plan

| Check | When |
|---|---|
| Changed links resolve; claims match release-skill.md, incident-skill.md and the cited sources | This specification |
| `tools/skills/validate-skills.sh` (with `LANG=C.UTF-8`), `check-skill-containment.py`, operating-guidance and role-prompt parity, `sync-plugin.py --check` | Implementation pull request |
| `./tests/test-p0-p4-contracts.sh` (about 36 minutes) | Implementation pull request |
| `tools/evals/run-skill-evals.sh --validate-fixture` for triage, release and incident cases | Implementation pull request |
| `python3 tools/evals/skill-activation/test_skill_activation.py` and the R-DESC-7 listing report | Implementation pull request |
| Held-out refreeze | After the user's R-EVAL-3 review |
| Formal review as `assistant-review` requires (at least two sibling-blind fresh passes for this size, then a fresh round 2 after fixes) | Before the implementation pull request is marked ready |
| Behaviour evals for R-IT-15 and R-SN-14, live activation trial | Owed; budget decided by the user |

## Implementation notes (2026-12-11)

- **Files.** `skills/assistant-issue-triage/` holds SKILL.md and `evals/cases.json` (15 behaviour cases covering every R-IT-15 outcome plus the R-IT-13 release handoff, the security-screen boundary and the canonical-link duplicate; 4 positive and 5 negative activation cases). No reference file: the method fits in SKILL.md, and D-IT-5 adds no vendor references.
- **Swaps.** Release step 1 and its handoffs name `assistant-issue-triage` for the reporter replies (R-SN-12); incident close and handoffs name it in both directions (R-SN-13). One release case and one incident case cover them (R-SN-14).
- **Description.** The R-IT-14 draft gained app-store reviews, "screens for escalation" and "drafts the reply and labels", and "users hurt now (assistant-incident)" in the exclusions. It is 467 characters; total first-class description characters rose from 6,066 to 6,533 (+467). The crowded-listing check was not run.
- **Activation suite.** An `issue_triage` routing row, `body_directs` for the triage skill and for release and incident (`assistant-issue-triage`), three neighbour pairs in `suite.py` and R-EVAL-7, four development cases (83 to 87) and six held-out cases (104 to 110: three positive, three neighbour). Skill-fixture activation cases grew from 96 to 105 (55 to 59 positive), which the activation test counts track. The user reviewed and approved the six new held-out cases on 2026-12-13 (R-EVAL-3), and the set is refrozen.
- **Review fixes.** One fresh independent review found 1 high and 13 medium or low findings, all fixed: the security screen no longer escalates an ordinary crash on the reporter's own file (and a case pins that line); triage continues after reporting an escalation; the duplicate search runs before `needs info` when the report has searchable text and severity is estimated for every report; a reporter's data file is opened only as a disposable copy; privacy names kinds of data left out, never values; the reason tracker comments share the batch card; eval forbidden substrings that a correct refusal could contain; weak required substrings; three missing behaviour cases; the release note wording; and these dependency-spec updates.

## Verification row amended (2026-12-15, v0.2.13)

The review row now reads as `assistant-review` requires ([workflow skill loading](workflow-skill-loading.md), R-WL-5). The build review recorded under Implementation notes was one pass, short of that rule; no later formal review is recorded here.

Return to the [specification index](README.md).
