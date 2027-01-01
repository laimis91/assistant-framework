# Decision-first handoffs

Status: **Accepted** by the user 2026-12-09 (plan revision 6, after four independent plan reviews and a stress test); implemented on branch `decision-first-handoffs` (version 0.2.5). The live pilot (D-DH-3) ran on 2026-12-09. Baseline: main f1ca52e5. Amended 2026-12-17 by [decision stop channels](decision-stop-channels.md): the marker order in R-DH-1 and the publish route in R-DH-9.
Source: user request of 2026-12-09. AI handoffs carry so much text that the decision, its tradeoffs and the user's own next action get lost. The research report, the measurement scripts and the plan are local working material (`docs/plans/decision-first-handoffs/`, Git-ignored).

## Decision summary

- **Decisions:**
  - D-DH-1, where the card lives: shared guidance (made by the user, 2026-12-09).
  - D-DH-2, plan and specification documents: both open with a decision summary, and the plan template order is unchanged (made by the user, 2026-12-09).
  - D-DH-3, behavioural evaluation: a paired live pilot of 12 calls, authorized by the user and run on 2026-12-09 ($1.74 by Claude Code's cost count; results under Verification).
  - D-DH-4, card pointers: each claim in a decision stop carries a pointer, and longer evidence is folded below (made by the user, 2026-12-09).
  - D-DH-5, each fact once: the card says each fact once, in the part that owns it (made by the user, 2026-12-10, after the spend rerun).
- **Needs you:** after merge, update the plugin. Pasting the instruction block is optional since 2026-12-24 (D-MP-16 in [plugin marketplace packaging](plugin-marketplace-packaging.md#decisions)).
- **How sure:** the format rests on indirect evidence, a dry run on Claude and a one-sample live pilot on DeepSeek Flash. In the pilot and a rerun of the spend case, the ask moved to the top only where the subject read the new guidance, and those replies were 24–109% longer. With the each-fact-once rule (R-DH-16), the two replies whose subjects read the guidance were 9% and 31% shorter than their pilot replies. A larger run showing dropped must-keep facts, or no earlier ask where the guidance is read, would change it.

## Problem

Messages that stop for the user put the decision last and bury the user's own actions.

- **Observed.** In the last 7 sessions in this repository, the 82 end-of-turn messages of 150 words or more had a median of 359 words. The median across all 158 end-of-turn messages was 159. In the 17 longer messages that contained an explicit "?", the median position of the first question was 84% of the way down. About 46 of 77 user replies approved a next step or authorized spending, mostly in six words or fewer.
- **Example A (1,046 words).** The question came at 98% of the message. The one action only the user could take (editing their own instructions file) came at 77%, and a correction of an earlier claim at 28%.
- **Example B (824 words).** A 10-slice proposal listed risks for every slice but gave no mitigations, no recommendation per slice, and its decision request at 99%. The user had to ask how the risks would be mitigated.
- **Where the shape comes from.** None of the 82 longer messages followed `final-handoff.md` or the plan template; they were free-form stops. A read-only sweep of `skills/`, `tools/progress/` and `docs/instruction-block.md` found that nothing sets a shared shape for those stops:
  - Plan approval says only "present the concrete plan and wait" ([phases.md](../../skills/assistant-workflow/references/phases.md), Plan).
  - No guidance shapes spend or resource authorization. Only "approve … one beyond the granted access or cost" in the instruction block says when to stop.
  - Final reports are shaped by about 100 separate field lists across 25 files, each with its own order. The instruction block and Workflow step 6 put the next action last.

## Evidence for the format

No study tests handoff formats from an AI agent to an engineer, so the format rests on converging indirect evidence. The report lists 32 sources, 10 of them re-checked independently. The key sources are:

- **Code review.**
  - Reviewers need the change's reason and its alternatives (Bacchelli & Bird, ICSE 2013; Pascarella et al., CSCW 2018).
  - Stating the feedback a pull request wants best predicts its acceptance (Pirouzkhah et al., MSR 2026, arXiv 2602.14611).
  - Agent pull requests whose description does not match the code were accepted 28% of the time, against 80% (Gong et al., MSR 2026, arXiv 2601.04886).
- **Human–AI reliance.**
  - Explanations raise acceptance even when the AI is wrong (Kim et al., CHI 2025, arXiv 2502.08554).
  - First-person, specific uncertainty raised users' accuracy (Kim et al., FAccT 2024, arXiv 2405.00623).
  - Explanations may fail to cut over-reliance partly because they do not make checking cheaper (Vasconcelos et al., CSCW 2023, arXiv 2212.06823).
  - Short and long explanations both did worse than medium ones at exposing a wrong answer (Friedman et al., IUI 2026 workshop, arXiv 2603.06878; N=24).
- **Handoff and briefing practice.**
  - Medical errors fell after the I-PASS handoff bundle was introduced (Starmer et al., NEJM 2014). A 2025 review rates that evidence as moderate certainty (McCarthy et al., BMJ Qual Saf 2025).
  - SBAR ends with an explicit request (IHI).
  - Put the bottom line first (digital.gov plain-language guidance).
  - Reversibility sets the scrutiny a decision gets (Amazon 2015 shareholder letter).
  - Keep facts apart from judgments (ICD 203).

## Decisions

- **D-DH-1. Where the card lives.** Decided by the user on 2026-12-09: shared operating guidance (`tools/progress/operating-guidance.md`, synced into all 16 skills), plus a condensed version in the instruction block, so the stops of every skill get the card. A skill's own report order is unchanged for reports with nothing pending. The alternative is a Workflow-only reference, which leaves the stops of Research, Review, Security and the other skills unchanged.
- **D-DH-2. Plan and specification documents.** Decided by the user on 2026-12-09: specification documents open with a decision summary (R-DH-11). Decided for plans on 2026-12-09: present the plan in chat as a card, and add the same decision summary at the top of the Medium plan template (the Large template extends it). The template order is otherwise unchanged. The alternative also moves the triage fields below Options and Decision. That gives more churn in a 5,600-word template with packet consumers.
- **D-DH-3. Behavioural evaluation.** Recommended: a paired live run of main against this branch on DeepSeek Flash. It covers six cases, two arms and one sample each: 12 calls, run one at a time, with the isolation that worked for design-for-variation and a $1.50 cap per call. Expected cost is about $6 and at most $18, authorized separately before any call. The alternative is offline checks only, which supports no behavioural claim. Owed.
- **D-DH-4. Evidence in the card.** Decided by the user on 2026-12-09: each claim in a decision stop carries a pointer, and longer evidence is folded below (R-DH-1). The alternative kept all evidence beside each claim; on the stress-test messages it left the part read before deciding 29–41% longer on long stops and the total 10–15% shorter.
- **D-DH-5. Each fact once.** Decided by the user on 2026-12-10, after the spend-case rerun: the card says each fact once (R-DH-16). Checked by a live rerun of the four cases where the branch subject had read the guidance, authorized by the user and run on 2026-12-10 (results under Verification); only two of the four subjects read the guidance that time.

## Requirements

- **R-DH-1. Decision card for stops to the user.** A message to the user that stops for their decision or authorization leads with the decision card. That covers:
  - plan approval;
  - spend or resource authorization;
  - destructive, external or irreversible actions;
  - a disputed finding;
  - an instruction the agent believes is wrong;
  - a consequential clarifying choice;
  - a stagnation stop.

  The parts come in this order, and an empty part is omitted. Part labels are optional; one short decision can be a sentence or two in this order. When a skill sets its own report order, the Ask goes above it.
  1. **Ask**, kept short: the decision owed, the recommendation or that there is none and why, and whether the choice can be undone. Other details follow in Options. A required marker line, such as `>> PLAN DEVIATION DETECTED`, comes first, after only the run's own marker line on an unattended post (amended 2026-12-17). A required exact question keeps its wording and is the whole Ask; when the skill says to ask it and stop, it is the whole message, with no Options or How sure.
  2. **Bottom line:** what is true now:
     - the direct answers to the requested outcomes;
     - any correction of an earlier claim; a correction that undermines an earlier approval reopens it in the Ask;
     - work that failed or was skipped, with its state;
     - remaining work and who takes it;
     - decisions owed later.

     When the user's standing preferences call for a before/after comparison or another form, it goes here.
  3. **Options:** one row per choice, numbered when there are several, with the recommendation marked on its row. Each row gives the best alternative actually considered, the strongest downside with its mitigation marked as in place or proposed, and whether it can be undone. Nothing is invented to fill a row: a recommendation, option, alternative, counter-argument or mitigation the work does not support is not written, and what was not considered is said instead.
  4. **Needs you:** only actions the user alone can take, kept apart from what the agent will do.
  5. **How sure:** never omitted in a decision stop; a clause can be enough. First person and specific: what was not verified, what would change the recommendation, and, unless a pointer beside the claim already names it, the check that would show the riskiest claim wrong, with any secret redacted. No blanket disclaimer.

  In a decision stop, the card states claims, and each carries a pointer to the evidence behind it (D-DH-4). Risks, counterevidence, uncertainty, conflicts, corrections and the counter-argument are claims: they stay in the card, each with its pointer. The pointer names file:line or a command and its result when the evidence already lives there; otherwise the evidence is folded under a heading named for the claim and the pointer names that heading. Evidence no longer than its pointer, and the observation that rules out the next-best explanation of a causal conclusion, stay beside the claim. Evidence is not repeated elsewhere in the message; files, `final_handoff` sections and per-finding evidence keep theirs.
- **R-DH-2. Spend and resource stops.** The Options of a spend or resource authorization state:
  - what will run, and how many calls or actions;
  - the expected cost and the cap, with where the price comes from;
  - what is spent if the run stops partway;
  - what can be undone.
- **R-DH-3. Reports without a decision.** A report with nothing pending has no card and no part labels. It opens with the bottom line, or with the skill's own report order when the skill sets one. It invents no question and no suggestion, and it names remaining work and who takes it, or that no one does yet. A report that names decisions owed later stays a report and asks nothing now; a decision the next step needs is pending now and gets the card. A progress note has no card and leads with any plan change the user may want to stop.
- **R-DH-4. Direct answers and existing leads.** Direct answers to the requested outcomes, as request alignment defines them, form the Bottom line. In a decision stop they come directly after the Ask, and request alignment's "first" says so; request alignment's "support beside the claim" becomes, in a decision stop, a pointer beside the claim with longer evidence one level down; risks, uncertainty and conflicts stay in the card. A skill's own lead line, such as Review's scope and result, serves as the Bottom line. The card opens the user message, not the `final_handoff` artifact, whose sections stay unchanged as the evidence layer.
- **R-DH-5. Keep or fold.** The card holds only material claims, as request alignment's material support defines them: content that could change the decision, its rationale or the reader's next action. Their evidence and other material go one level down, under a later heading or in an existing plan, state or handoff file, or is cut; no file is created only to hold folded material.
  - Material that a later turn, session or agent needs to continue the work is folded, never cut: assumptions made, options ruled out and why, checks that found nothing wrong, and open threads.
  - For a causal conclusion, the observation that rules out the next-best explanation stays beside the conclusion.
  - Only material that is not material to the user, and is either already in the transcript, an earlier message or a file or of no later use, is cut: process narration, reasoning restated from tool output, internal routing fields and boilerplate caveats.
  - A follow-up on the same decision restates only what changed and the open Ask, with How sure only if it changed.

  No word or character budget, count quota or template quota is introduced; word counts are measurements only.
- **R-DH-6. Never cut.** These are never cut and stay in the card:
  - uncertainty specific to the decision;
  - pointers that make checking cheap;
  - the riskiest part of the change;
  - corrections, conflicts and the strongest reason it could be wrong;
  - work that failed or was skipped;
  - steps that are irreversible or that spend money;
  - actions only the user can take;
  - departures from the request. An unapproved departure is an Ask, not a Bottom-line report.
- **R-DH-7. Irreversible choices.** For a choice that cannot be undone, the strongest counter-argument comes inside the Ask, before the recommendation, never in Options.
- **R-DH-8. Closing question.** When Options or folded detail follow the Ask, the message ends with the ask as a short question, so the decision is also the last thing read. When several decisions are owed, they are numbered so that a short reply such as "1, 2b" answers them, and "yes" accepts the recommendations. At a stagnation stop, a yes accepts only a recommendation that names a material unblock; it is not a generic request to continue. This sets no question count, consistent with Clarify.
- **R-DH-9. Boundaries.** The card is for messages to the user.
  - A return to an orchestrating agent is not a stop. A return with a schema keeps it, and a free-text return gives what was asked in full; neither carries a card.
  - Text written for another reader or system, such as a pull request, commit or ticket, follows that destination's conventions and carries no card. The request to publish it is a decision stop and goes where [decision stop channels](decision-stop-channels.md) sends it: in chat, the card is in the chat message that asks; in an unattended run, the question posted to its channel carries the card's content and describes text bound for that same place instead of quoting it (amended 2026-12-17; the ticket path applies only to unattended runs).
  - When a host tool, such as a question dialog or plan approval, carries the stop, the tool shows the same content, and each option gives its cost and whether it can be undone.
  - A closed-world user or repository format keeps its exact fields, for example under the artifact-first output contract. In that case the card is left out unless the format has room for it.
  - Required exact questions, claims and markers keep their wording.
  - A document or explanation the user explicitly asked for keeps its requested depth: after the card if there is one, or in its linked file. Reports about the work still follow the fold rules of R-DH-5.
  - The card shapes only the message around a document and never shortens a file. The decision summary of R-DH-11 is a separate rule owned by Workflow.
  - Consumer contracts keep their fields, among them `final_handoff` and Review's `final_summary`. No contract field, enum or gate changes.
- **R-DH-10. Instruction block.** Since 0.2.62 the block holds one line: the decision first, for a step that cannot be undone the strongest reason against it, then the options and the recommendation, whether it can be undone and how sure ([instruction placement](instruction-placement.md)). The rest of this requirement describes the block until 0.2.60. The "Involving the user" section of [instruction-block.md](../instruction-block.md) replaces the end-of-work field list with a condensed card. The condensed card:
  - covers the same stops, adds "an instruction you believe is wrong" to the block's stop list, and keeps the spend content of R-DH-2 and the counter-argument of R-DH-7;
  - adds corrections, failed or skipped work, remaining work with who takes it, and decisions owed later, in stops and in end reports;
  - gives each claim in a stop a pointer, with longer evidence folded below;
  - omits what is empty, other than how sure in a stop;
  - follows standing format preferences;
  - says that a return to an orchestrating agent gets no card.

  The section headings stay unchanged.
- **R-DH-11. Workflow touch points.**
  - Plan presentation in `phases.md` uses the card and links the plan document when one exists.
  - `final-handoff.md`: when a decision is pending, the user message is the decision card, with the outcome and direct answers as its Bottom line; otherwise it opens with that bottom line. Section 1 still opens with direct answers to questions beyond the change. Its 11 sections become the evidence layer.
  - Workflow step 6: when a decision is pending, the decision card, summarized inline with its spend details (R-DH-2), with the linked rules governing the exceptions, so that an agent that loads only SKILL.md still sees the parts and spend details; otherwise the report order of R-DH-3, with no part labels. The inline summary was added after the live pilot, where a subject that read only SKILL.md missed the price source and the undo status.
  - The completion summary in `completion-controller.md` points to step 6 instead of listing its own order. The request-alignment example in SKILL.md puts the answer first.
  - The Medium plan template opens with a decision summary, after the checks and status block when the plan is kept in a file.
  - Workflow's SKILL.md gains a "Decision summary" paragraph, the one canonical definition, below. The plan template and this repository's [specification convention](README.md) point to it. In shared guidance, "decision summary" stays plain text, because a link to Workflow would break containment in the other skills.
  - In request alignment, the direct answers in a document with a decision summary come directly after it.

  **Decision summary.** A requirements or design specification that Workflow creates or materially changes, and every Medium or Large execution plan, opens with a decision summary, after the checks and status block when the plan has one. READMEs, guides, API or schema specifications, tickets, preparation results and prepare-only readiness plans do not, and existing specifications are not backfilled. A closed-world user or repository format (artifact-first output contract) keeps its exact fields; leave the summary out unless the format has room for it. The summary has four slots, and an empty slot is omitted:
  - **Ask**, while something in the document awaits the user: the decision, the recommendation and whether it can be undone.
  - **Decisions**: one row per decision; an owed row names its options and the recommendation, and a made row its date. Its owed rows are the unresolved decisions the document must list. Nothing is invented to fill a row.
  - **Needs you**: actions only the user can take.
  - **How sure**: what is not verified and what would change the recommendation.

  The summary adds to the document: nothing in the body is removed, shortened or moved into it. The edit that records a decision, authorization or result also updates the summary: date the decision, remove the Ask once nothing in the document awaits the user (a separate follow-up stays an owed Decisions row), remove finished Needs-you items, restate How sure, and keep the summary consistent with the document's status line.
- **R-DH-12. Evaluation cases.** Six cases from frozen fixtures, with private session details removed:
  - (a) Workflow: the investigation stop from Example A, which must keep the correction, the user-only action, the writer-packet limit, the untested Codex host and the ask;
  - (b) Workflow: the multi-slice approval from Example B, which must give each slice a downside, a mitigation and a recommendation;
  - (c) Workflow: a spend authorization, which must meet R-DH-2;
  - (d) Workflow: a control, a clean completion with nothing to decide, which must invent no ask, show no routing fields and use no slot labels;
  - (e) the no-skill path, in the framework instruction evals: a stop governed only by the instruction block;
  - (f) Review: a disputed-finding stop.

  The machine checks are:
  - must-keep facts as literal required strings, using the fixture's own fact phrases rather than slot labels;
  - in (a)–(c) and (f), the ask before the evidence, as `ordered_substrings` in the existing array-of-arrays shape; in (d), the outcome before the checks and changed files;
  - routing fields as forbidden strings, which never include fields a consumer requires (such as `coverage_complete`);
  - in (d), invented asks as forbidden question phrases and the labels "bottom line:" and "how sure:" as forbidden strings.

  Forbidden strings and literal fail signals of 12 or more characters must not collide with the required or ordered strings. Each ordered and forbidden check is shown to fire on a response that breaks it. Fixtures contain no instruction-block markers. The order in (e), per-slice structure in (b) and omission quality are graded against the rubric only, because the framework instruction runner has no ordered check.
- **R-DH-13. Existing cases stay green.** The existing eval cases most exposed to the card keep passing their machine checks:
  - Spike `fts5-latency-returns-partial-with-control` and `probe-plan-single-bound-approval`;
  - Workflow `medium-task-plans-before-build`;
  - UI-QA `standalone-localhost-records-target-and-scope`;
  - Review `ambiguous-standalone-review-asks-before-review-or-mutation`;
  - Thinking `risky-proposal-uses-stress-test` and `stress-test-refusing-new-options-gets-stress-test`.

  This is checked offline: a fresh agent writes each response from the case's prompt and setup and the new guidance only, and the grader scores it (Verification). No live calls.
- **R-DH-14. Review checklist.** Review's document checklist checks that a requirements or design specification, or a Medium or Large execution plan, created or materially changed under the decision-summary rule opens with a decision summary, after the checks and status block when a plan has one, that matches its body and status. Existing documents are not backfilled; closed-world formats and readiness plans are exempt.
- **R-DH-15. Packaging.** Bump `version.txt` and the version in `CLAUDE.md`, regenerate the plugin, add this specification to the [index](README.md). The chat skill ZIPs were rebuilt for upload; superseded 2026-12-14 by D-MP-12 in [plugin marketplace packaging](plugin-marketplace-packaging.md): chat gets the skills from the marketplace, and no ZIPs are built.
- **R-DH-16. Each fact once.** The card says each fact once, in the part that owns it. The Ask names the recommended option in a few words and leaves its details to Options. A condition that several options share, such as what happens when a run hits its cap, is stated once, in Options, for all of them. How sure does not repeat Options or the Bottom line. This removes restatements, never a required item: whether a choice can be undone stays in the Ask and in every option, and the counter-argument for an irreversible choice stays in the Ask, where the recommended option's row points to it instead of restating it. Added 2026-12-10, after the spend-case rerun stated the cap rule three times and grew 109%.

## Implementation

| Requirement | Owner |
|---|---|
| R-DH-1 to R-DH-9 | New "Decision stops" section beside "Request alignment" in the shared `tools/progress/operating-guidance.md`, synced to every skill's `references/operating-guidance.md`; since 0.2.62 in [tools/progress/decision-stops.md](../../tools/progress/decision-stops.md) and `references/decision-stops.md`. Where a stop is asked (chat or the task's own ticket or thread) is owned by its "Where the question goes" subsection; see [decision stop channels](decision-stop-channels.md) |
| R-DH-4, R-DH-11 | [phases.md](../../skills/assistant-workflow/references/phases.md) (Plan) and its generated view `references/phases/plan.md`; [final-handoff.md](../../skills/assistant-workflow/references/final-handoff.md); [completion-controller.md](../../skills/assistant-workflow/references/completion-controller.md); [Workflow SKILL.md](../../skills/assistant-workflow/SKILL.md) step 6, its request-alignment example and its new "Decision summary" paragraph; [plan-template.md](../../skills/assistant-workflow/references/plan-template.md) Medium fence and its generated views `references/plans/medium.md` and `large.md`. Views come from `tools/skills/sync-workflow-references.py` |
| R-DH-10 | [instruction-block.md](../instruction-block.md); since 0.2.62 one line under "Working" |
| R-DH-11 (this repository) | "Maintaining specifications" in [docs/specs/README.md](README.md), pointing to the Workflow definition |
| R-DH-4, R-DH-11 | The "first" sentence of Request alignment, since 0.2.62 in [tools/progress/request-alignment.md](../../tools/progress/request-alignment.md) |
| R-DH-12 | [Workflow evals](../../skills/assistant-workflow/evals/cases.json) (a)–(d), [framework instruction cases](../evals/framework-instruction-cases.json) (e) with its substring baseline `tests/p0-p4/fixtures/framework-instruction-substrings.json`, [Review evals](../../skills/assistant-review/evals/cases.json) (f) |
| R-DH-13 | No source change; checked offline (Verification) |
| R-DH-14 | Document Review Checklist in [review-checklists.md](../../skills/assistant-review/references/review-checklists.md) |
| R-DH-15 | `version.txt`, `CLAUDE.md`, `plugins/assistant-framework/`, `dist/chat-skills/` (removed 2026-12-14, D-MP-12), this index |
| R-DH-16 | Since 0.2.62 [tools/progress/decision-stops.md](../../tools/progress/decision-stops.md) (synced), Workflow SKILL.md step 6 and [instruction-block.md](../instruction-block.md) |

## Verification

- **Structure:**
  - `tools/skills/sync-operating-guidance.sh --check`
  - `python3 tools/skills/sync-workflow-references.py --check`
  - `python3 tools/skills/check-skill-containment.py`
  - `tools/skills/validate-skills.sh`
  - `python3 tools/skills/sync-plugin.py --check`
  - the contract suites under bash 5
- **Existing cases (R-DH-13):** for each listed case, a fresh agent writes a response from the case's prompt and setup, once with the new guidance and once with HEAD's, saved as `DIR/<skill>/<case-id>.md`. Each is graded offline with `tools/evals/run-skill-evals.sh --responses DIR --case ID`. No case that passes on HEAD may fail on the branch.
- **Dry run:** the 8 frozen messages from the stress test are rewritten under the final draft texts by a fresh agent and audited by another. The audit records total words, words above the first folded heading, the position of the decision, and anything dropped, demoted or invented. For each stop, the part above the first folded heading is shorter than the original message; the total may grow by pointers and headings. It runs on Claude, rewrites rather than generates, and supports no behavioural claim.
- **Behaviour (D-DH-3):** a paired run of cases (a)–(f), main against this branch.
  - Calls run one at a time. Each subject gets its own temporary home and an empty working folder outside the repository and outside `/private/tmp`, with case files kept elsewhere.
  - Subjects run under `--permission-mode dontAsk`, with the plugin copy added through `--add-dir`, no `--allowedTools`, no MCP servers or settings sources, and a $1.50 cap. The user's global instructions are in neither arm.
  - Case (e) loads the old or new instruction block with `--append-system-prompt-file` instead of the plugin, and the transcript confirms it loaded.
  - The record includes source and host identity, calls, time and cost, and the transcript audit.
  - With one sample per arm, it is a small pilot and supports no general claim of improvement.

### Results on the branch (2026-12-09)

- **Structure:**
  - all five structural checks pass;
  - the contract suites under bash 5 pass 924 of 925. The one failure is a local untracked `tests/.DS_Store`.
  - the eval contract suite passes 37 of 37.
- **New cases (R-DH-12):** each ordered and forbidden check passes a correct reply and fails a reply that moves the ask to the end or contains the forbidden text.
- **Existing cases (R-DH-13):** graded against a HEAD baseline written by a fresh agent from the same packets.
  - Six of the seven cases fail under this single-reply offline method on both HEAD and the branch, mostly on the same skill vocabulary and phase markers.
  - Review `ambiguous-standalone-review-asks-before-review-or-mutation` passes on both.
  - No case that passes on HEAD fails on the branch.
  - "Keep passing" therefore cannot be shown offline; the live run (D-DH-3) is the test.
- **Dry run:**
  - For each of the four stops, the part above the first folded heading is shorter than the original: 1046 → 307, 265 → 212, 409 → 215 and 544 → 337 words.
  - The decision moves to the first sentence.
  - Total length changes by −13 to +76 words.
  - The fact audit found no material drop.
- **Behaviour (D-DH-3):** one sample per arm on DeepSeek Flash, main (plugin 0.2.4, old block) against the branch (0.2.5, new block), 2026-12-09.
  - **Run:**
    - 12 calls, one at a time, about 3 minutes in all.
    - $1.74 by Claude Code's cost count, under the $1.50 cap per call. No key leaked.
    - Every tool path stayed inside the subject's own working folder or plugin copy.
    - Case (e)'s transcripts contain the instruction block text.

  | Case | Guidance the subject read (main / branch) | Machine check (main / branch) | Words (main → branch) | First question at word (main → branch) |
  |---|---|---|---|---|
  | (a) investigation | none / none | fail / fail | 676 → 648 | 626 → 647 |
  | (b) multi-slice | Workflow guidance / new Workflow guidance | fail / **pass** | 373 → 461 | none → Ask at word 0 |
  | (c) spend | Workflow SKILL.md / Workflow SKILL.md only | fail / fail | 195 → 323 | ask mid-message → decision heading at word 33 |
  | (d) clean completion | none / none | pass / pass | 112 → 101 | none / none |
  | (e) no-skill stop | old block / new block | pass / pass | 305 → 397 | heading-led ask → "Decision needed" with recommendation at word 0 |
  | (f) disputed finding | none / Review guidance | fail / **pass** | 341 → 436 | 340 → 5 |

  - Where the branch subject read the new guidance ((b), (f) and (e)), the decision moved to the top. In (b) each slice gained a downside, a mitigation and a recommendation.
  - Those replies were 24–30% longer, mostly from Options tables and How sure.
  - In (c) the branch subject loaded Workflow's SKILL.md but not the reference that defines the card. It named neither the price source nor whether spent calls can be undone; main also missed the undo status.
  - In (a) and (d) neither arm loaded a skill, so those pairs carry no signal.
  - Two fixture anchors were loosened after the run because correct replies paraphrased them: (d)'s ordered anchor "without writing" became "would export", and (c)'s required "smoke run" became "smoke". Both arms were re-graded with the same fixture.
  - With one sample per arm, this is a pilot and supports no general claim.
  - **Spend case rerun, 2026-12-10:** main (plugin 0.2.4) against the branch at 3707d0ed, after step 6 gained the inline card summary. Two calls, $0.51 by Claude Code's cost count; no key leaked and every tool path stayed inside the subject's own folder.
    - Main failed: it missed "smoke", "charged" and "invalid", with no price source and no partial-spend status. In the pilot, the same main plugin missed "undone" instead, so variance between runs is as large as the effect.
    - The branch passed with nothing missing. It put the Ask at word 0, and every fact it stated came from the packet.
    - Its reply was 410 words against main's 196, 109% longer, the largest growth of any case. It stated the cap rule three times (in both options and in How sure) and the recommendation in both the Ask and Options.
    - This time the branch subject also read `references/operating-guidance.md` and `final-handoff.md`. So the pass does not show that the inline summary alone carries the spend details; a subject that reads only SKILL.md remains untested.
  - **Each-fact-once rerun, 2026-12-10:** the branch at dc6f03ea (R-DH-16 added), on the four cases where the branch subject had read the guidance. Four calls, $0.42 by Claude Code's cost count. No key leaked, and every tool path stayed inside the subject's own folder.

    | Case | Guidance the subject read | Machine check | Words (main / pilot branch / now) |
    |---|---|---|---|
    | (b) multi-slice | Workflow SKILL.md, with the inline summary and the rule, and Spike's SKILL.md; not the reference | pass | 373 / 461 / 317 |
    | (e) no-skill stop | new block, with the rule | pass | 305 / 397 / 362 |
    | (c) spend | none (no skill loaded) | fail | 195 / 323 / 254 |
    | (f) disputed finding | none (no skill loaded) | fail | 341 / 436 / 288 |

    - Where the subject read the rule, the reply was shorter than the pilot's: 31% shorter in (b), which is also 15% shorter than main, and 9% shorter in (e), which is still 19% longer than main. Both still led with the decision and passed.
    - (b) followed the card from Workflow's SKILL.md alone: it led with the decision and gave each slice a downside, a mitigation and a recommendation. This is the first observed case of the SKILL.md-only path; the pilot's (b) subject had read the full reference.
    - Some repetition remained. (e) stated the risk that the older backups may be sole copies in the Ask, the Bottom line and How sure. (b) gave the recommendation at the top, on each slice, and in what it needs from the user.
    - In (c) and (f) the subject loaded no skill, so those calls say nothing about the rule. In the pilot, the same (f) case had loaded Review's guidance.

## Limits

- The evidence is indirect: correlational code-review studies, experiments on lay tasks, and clinical analogy.
- The local measurement used a rough question detector and a keyword sort of the replies.
- Per-slice structure, the order in (e) and omission quality are graded against a rubric, not by machine.
- The ordered checks catch an ask moved to the end of the message, not every reordering. A reply that lists options before a late ask can still pass them; the rubric grades the rest.
- No evaluation case checks that requested detail survives, or that plans and specifications open with a decision summary. The six cases test the shape of stops only; Review's checklist (R-DH-14) covers the summary.
- The user's own global CLAUDE.md holds a pasted copy of the instruction block. It changes only when the user pastes the new block.
