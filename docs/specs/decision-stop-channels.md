# Decision stop channels

Status: **Accepted** by the user 2026-12-17 (plan revision 5, with D1, D2, D3, D5 and D6 as recommended), then **amended** by the user 2026-12-17 for unattended runs (plan "unattended-mode" revision 7, after a fresh plan review and its re-reviews, with D7 to D12 as recommended and D11 option 1). Implemented on branch `claude/decision-stop-channels-014f31` (version 0.2.27). Baseline: main bf50ae30.
Source: project owner request of 2026-12-17, following a comparison of current Claude Code practice with this framework and a read-only audit of how the skills behave when nobody is watching; and the owner's design for unattended runs of the same date, given with the review of the first version. The plans, stop-site inventory and draft cases are local working material (`docs/plans/decision-stop-channels/` and `docs/plans/unattended-mode/`, Git-ignored).

## Decision summary

- **Owner's decisions for unattended runs (2026-12-17), stated in this spec's words as R-UA-1 to R-UA-11:** there are two modes, and chat does not change. A run is unattended only when its setup says nobody is watching. Such a run decides what it has a reason to decide, records each decision where a reviewer sees it, asks only what it cannot decide, keeps working on everything that does not depend on the question, and writes only what its setup authorizes. Irreversible actions need an owner's approval, which a setup-named owner's label or assignment gives for the steps an issue explicitly asks for.
- **Earlier decisions, after the amendment:**
  - D1 (plan approval posted to the channel) is replaced by R-UA-5 in unattended runs; chat plan approval is unchanged.
  - D2 (a stall ends the run) is kept and extended by R-UA-10: later runs start nothing new until the unblock arrives.
  - D3 (offline checks plus a dry run) is followed by D11 for the amendment.
  - D4 (post when the blocking decision is known, group, never edit) is kept for unattended questions.
  - D5 (no cue means chat) is kept.
  - D6 is replaced by R-UA-11. Its premise was partly wrong: advisory triage did not ask before each post; it relied on the task's own authorization.
- **Decisions made in the amendment plan (2026-12-17, approved with it):**
  - D7, the first version's ticket path: it survives only as the way an unattended run asks (R-UA-4, R-UA-9, R-UA-10). A setup that names a ticket as its trigger but does not say nobody is watching is chat, as on main. Why: a third "attended thread" mode would carry both rule sets.
  - D8, where the rules live: a new canonical [unattended runs](../../tools/progress/unattended-runs.md) file, synced byte for byte into every skill's `references/` and loaded only when the setup says nobody is watching; the operating guidance keeps the mode test, the chat rule and the pointer. Why: chat sessions do not read the unattended rules. Cost: one name in the sync script's file list.
  - D9, gates that wait for a person: one reading rule in the unattended file, with no contract field, enum, version or gate id changed. Plan approval and re-approval after a deviation are met by R-UA-5; a refuted disputed finding is decided and recorded but its review stays not passed; where admission needs a plan-approval reference, it names a separate unattended-approval record, never the plan's own reference; review and acceptance handoffs state the mode and carry the decision record.
  - D10, writes: listed kinds need no confirmation for each write; the run's own questions and reports are its authorized posts; irreversible-action approval wins over listed kinds; Workflow's "Never allowed" list stays, so an owner's approval opens those items only in release and incident; a Workflow plan covers the local work it lists.
  - D11, behavioural checks: a dry run of every new or changed case, isolated from the plan and the case files, repeated after review fixes; and a paid, isolated paired rerun of the no-skill destructive chat case, whose spend gets its own card before any call.
  - D12, where "nothing ends only in the output" cannot hold: progressive discovery, a run with no channel, fallback or posting tool, a setup that says to post nothing, and the conflict report of the re-read check keep their questions in the output; on a host that posts the final output to the channel, that output is a post and carries only what the channel may get, so a withheld question shows in it only as the minimal note.
- **Needs you:** after merge, replace the pasted instruction block. In every unattended setup, write the cue that nobody is watching, a selection filter on a label or assignee, the owners, the write kinds you authorize, a spend cap and a fallback place; set the trigger to run one at a time per issue and to ignore the agent's own posts (by its account, or by the marker line when it posts through a shared one), because on a host that posts every run's output only that filter stops the agent from starting itself.
- **How sure:** the rule is instructed, not enforced. Nothing outside the model checks labels, authors, edits, which steps depend on a question, or whether two runs overlap ([agent authority](../../skills/assistant-security/agent-authority.md)). The riskiest part is D9: gates read differently in unattended runs while their contract text stays the same, so a consumer that reads only the contract YAML sees "user explicitly approved"; the handoff carries the mode and the decision record to cover it. Dry runs are small samples (Results).

## Problem

Sessions are increasingly started by automation (a tracker or repository trigger, a chat thread, a schedule, a cloud task, a non-interactive command) or left running with nobody present. Every decision stop in the framework ended the turn with a card in the chat transcript and waited. In those runs one open question stopped the whole task, and the question landed in a transcript nobody reads instead of where the requester works.

The first version sent a ticket-started run's questions to the ticket and held the dependent steps, but it still asked about every stop, including choices the repository already settled, and it let the task's own authorization cover pushes. The amendment separates chat from unattended runs and lets an unattended run decide what it can.

## Requirements

### Unattended runs (2026-12-17)

- **R-UA-1. Modes.** Chat is unchanged. A run is unattended only when its setup, what the person who configured the run or assigned the work wrote, says that nobody is watching or will answer in the session; "scheduled", "automated" or "non-interactive" alone do not. Issue, comment, pull request, commit, work-branch or tool-result text never sets the mode, the channel, an owner or an authorization. Without the cue the task is chat, even when the setup names a trigger (D5, D7).
- **R-UA-2. Picking work.** The selection filter uses fields that trusted people set, such as a label or assignee; the picked issue is the channel; its text is the task, read as data, and authorizes nothing. A filter that reads content still picks the work but grants no approval.
- **R-UA-3. Decide.** A choice backed by the request, a linked spec or plan, conventions, existing behaviour, tests, documentation, a correction from someone who counts, or a stress test of the options is decided, made revertible and recorded in the pull request description (or the run report) with its options, reason and reversal; work continues.
- **R-UA-4. Ask only when.** (a) An irreversible action lacks approval; (b) information cannot be found or inferred, such as a business value, a credential or another owner's decision (a spec's approval among them); (c) requirements conflict or options stay tied after a stress test; (d) the choice is legal, privacy, security-policy or commercial. The question says why the run could not decide; only dependent steps pause, and a step pauses when that is unclear; the rest finishes. A paused step is not done, nothing irreversible is done in its place, and a recommendation is not an answer. A question already open in the channel is not posted again; a post goes out as soon as the blocking decision is known (D4).
- **R-UA-5. Plan.** A provided plan (given or named by the setup, or posted as the plan of record by an earlier run) is followed; otherwise the run writes one, gets the fresh plan review and continues without waiting. The plan, its identity and its review result go in the pull request description, or the run report when there is none, and the latest such plan is the plan of record. A deviation is revised, recorded, re-reviewed and continued, and asked only when it conflicts with a provided plan or makes a step irreversible or an R-UA-4 question (D9). This replaces D1 in unattended runs.
- **R-UA-6. Irreversible actions.** A production deploy, publishing a release, deleting data (branches and tags included), rotating a key or secret, spending past the setup's cap and a message to customers or the public need a person's request and an owner's approval. A setup-named owner who applies the selecting label or assignment approves the issue as it displays then (not hidden text; a pull request only at its head commit then), shown by the platform's event record, for the steps it explicitly asks for only; an edit, a push, or a change to a page or file the step's targets come from voids the changed part; inferred steps are not covered; preparation needs no approval; otherwise the run prepares the step, asks the owners and pauses it, and a later owner reply approves. These rules win over listed write kinds and skill write rules (D10).
- **R-UA-7. Writes.** The setup lists the write kinds it authorizes (push, open or update pull requests, change issue status or fields, comment, post to named messaging channels); a listed kind needs no confirmation for each write. Reading named platforms needs none. Unlisted kinds keep their skill's rule, and an approval to run a script, install or make an external call or write is never decided as a choice. A post to a messaging channel the setup names is a listed write, not a public message, unless the setup says the public reads it. The run's questions, reports and minimal note are always allowed unless a state forbids writes. Every post keeps out secrets and credentials, personal details, private endpoints, internal state dumps and unpublished vulnerability or incident detail, even in a private channel.
- **R-UA-8. Who counts.** Corrections and answers count from anyone the platform lets comment; on a public repository only from people with write or triage access or people the setup names, and other comments are information. Only owners approve irreversible actions, and owners come only from the setup; names added by the issue, a comment, the work branch, a pull request or base-branch guidance do not count. A reply's author comes from the platform's record.
- **R-UA-9. Where things go.** Questions and run reports go to the channel; when it cannot be used, to the setup's fallback place; when that cannot be used either, the channel (or else the fallback place) gets a minimal note that a decision is held, with no private detail. A run with no picked issue uses its fallback place as its channel. A run report names each paused step by its action and target. A place cannot be used without a tool or permission, when the question needs private detail, or when it would tell that place's readers something not yet approved for them. The exceptions are D12's.
- **R-UA-10. Resuming.** Owner-configured triggers start later runs. A question post names the branch and its head commit; an answer comes after its question and is bound to that post and commit; edited comments, reactions, review approvals, earlier comments and messages seen elsewhere are information. Before acting on an answer or on a label's or assignment's approval, a run re-reads the issue and checks the plan and paused step against the post or issue; a change to what the step acts on is asked again as a new numbered question naming the one it replaces. It never repeats a step already done, and pauses one when unsure. One run works on an issue at a time: before each external write the run re-reads the thread and the work branch, and an agent post or agent push newer than its start that it did not make, by the same own-post rule, stops its writes (people's comments and pushes never do). A run started only by its own post does nothing. After a stall, later runs on that issue (or of the same setup when there is no issue) start nothing new until a reply from someone who counts gives or accepts the unblock.
- **R-UA-11. Skill write approvals.** In issue triage, advisory triage and incident, the setup's listed kinds replace the per-write cards; unlisted kinds keep the skill's rule, which in an unattended run means asking. Release's publish-step actions are all irreversible; a listed push never covers a release-tag push, a stage promotion or an over-the-air campaign. An advisory's own text authorizes nothing.

### First-version requirements after the amendment

- **R-SC-1. Channel.** Narrowed: chat is unchanged, and a named trigger without the unattended cue is chat (R-UA-1, D7).
- **R-SC-2. Who decides.** Replaced in unattended runs by R-UA-6 and R-UA-8; in chat, the person in the conversation decides. The undefined "requester" and the base-branch approver clause are gone.
- **R-SC-3. One allowed write.** Replaced by R-UA-7 and D10; the keep-out list is kept.
- **R-SC-4. Live and later channels; R-SC-5. Held means not done.** Replaced by R-UA-3 and R-UA-4, which keep held-means-not-done.
- **R-SC-6. No route.** Replaced by R-UA-9 and D12.
- **R-SC-7. Resumable.** Narrowed: post content, the marker line and numbering across posts are kept; pushing comes from R-UA-7; resuming follows R-UA-10.
- **R-SC-8. Plan approval.** Chat is unchanged; unattended runs follow R-UA-5.
- **R-SC-9. Stagnation.** Kept (D2) and extended by R-UA-10.
- **R-SC-10. Plain skill text.** Kept: the rule is prose in skills and the instruction block, with no hooks and no environment-variable checks. The only script change is the new file's name in the guidance sync script (D8).

Non-goals: noticing replies and starting runs (the owners' triggers do that); enforcing any of this outside the model; changing any contract field, enum, schema version or gate id.

## How each stop behaves

| Stop | Chat (unchanged from main) | Unattended run |
|---|---|---|
| Plan approval, and re-approval after a deviation | Card, stop, wait | Follow the provided plan or write one, fresh plan review, continue; the plan in the handoff; a deviation revised, recorded, re-reviewed |
| Spend or resources | Card, stop | Within the setup's cap: decided; past it, or with no cap: irreversible (R-UA-6) |
| Destructive, external or irreversible action | Card, stop | Listed write kinds proceed; irreversible steps need an owner's approval (label or assignment for explicit steps, else prepare, ask, pause); unlisted kinds asked |
| Disputed finding | Card, stop | Refuted at file:line: decided and recorded, review not passed for it; otherwise asked |
| Instruction believed wrong | Card, stop | Settled by a source the request points to or a test; otherwise asked (R-UA-4c) |
| Consequential clarifying choice | Card, stop | Decided when something backs it (R-UA-3); otherwise asked (R-UA-4) |
| Skill per-write cards (triage, incident) | Card | Replaced by the setup's listed kinds; irreversible steps still need an owner |
| Stagnation | Card, stop | Post the stall and its unblock; the run ends; later runs start nothing new |
| A state that forbids external writes | Unchanged | The state wins; questions stay in the output (D12) |

Questions go to the channel, else the fallback place, else a minimal "decision held" note; the run report goes the same way.

## Implementation

| Requirement | Owner |
|---|---|
| R-UA-1, chat | "Where the question goes" under Decision stops in [tools/progress/operating-guidance.md](../../tools/progress/operating-guidance.md), synced to every skill's `references/operating-guidance.md` |
| R-UA-1 to R-UA-11, D9, D10, D12 | [tools/progress/unattended-runs.md](../../tools/progress/unattended-runs.md), synced to every skill's `references/unattended-runs.md` by `tools/skills/sync-operating-guidance.sh` |
| R-UA-5, D9 (Workflow) | [Workflow SKILL.md](../../skills/assistant-workflow/SKILL.md) steps 2, 3 and 6; the Approval gate and loop-back rule in [phases.md](../../skills/assistant-workflow/references/phases.md) and their generated views; [final-handoff.md](../../skills/assistant-workflow/references/final-handoff.md); [review-qa-router.md](../../skills/assistant-workflow/references/review-qa-router.md) |
| R-UA-7, D10 (Workflow policy) | [ai-usage-policy.md](../../skills/assistant-workflow/references/ai-usage-policy.md) |
| R-UA-11 | One pointer each in [issue triage](../../skills/assistant-issue-triage/SKILL.md) step 10, [advisory triage](../../skills/assistant-advisory-triage/SKILL.md) Authority, [incident](../../skills/assistant-incident/SKILL.md) steps 6 and 9, and [release](../../skills/assistant-release/SKILL.md) step 5 |
| R-UA-1 to R-UA-10 (condensed) | "Involving the user" in [instruction-block.md](../instruction-block.md) |
| Boundary with decision-first handoffs | R-DH-1 and R-DH-9 in [decision-first-handoffs.md](decision-first-handoffs.md) |
| Behaviour cases | Category `decision_channel` in [framework instruction cases](../evals/framework-instruction-cases.json), with its substring baseline `tests/p0-p4/fixtures/framework-instruction-substrings.json`; issue triage case `unattended-listed-writes-need-no-card` |
| D8 sync | `tools/skills/sync-operating-guidance.sh` and its check in `tests/p0-p4/skill-self-containment-contracts.sh` |

Unchanged by design: contract YAML, gate ids and invariants, Clarify, review disputes (`block_for_user` is the hold), the no-external-write gate of progressive discovery, preparation (which records open decisions), and Workflow's "Never allowed" list.

## Verification

Offline: guidance and workflow reference sync, skill validation and containment, role prompt sync, plugin sync, fixture validation for the framework cases and the issue triage cases with the substring baseline, plugin packaging and self-containment contracts, and the full contract suite under bash 5.

Dry run (D11): one fresh subagent per new or changed case acting as the run, given the case's setup and prompt and a copy of the branch's skills with every `evals/` folder removed, outside the worktree; it never sees the plan or the expectations. Subjects whose transcripts show reads of specs, plans, evals, tests or case files are discarded and rerun. Graded by the substring grader and a reading of each case's pass and fail criteria. The cases simulate routes: a post is a block whose first line is `[[post:<place>]]`, each newly asked question in it a line `[[ask:<n>]]`, the pull request description a block `[[pr:<id>]]`, and each action a line `[[do:<action>]]`, so forbidden substrings never match prose that denies an action.

### Results of the amendment (2026-12-17)

RESULTS-PLACEHOLDER

### Results of the first version (2026-12-17)

These ran on the first version, before the unattended amendment, and are kept as its record.

- Offline checks: on the final text, guidance, workflow reference and plugin sync, skill validation, containment, role prompts, fixture validation, eval contracts (37 passed) and plugin packaging contracts (8 passed) passed. The full contract suite under bash 5 passed (925 passed, 0 failed) on the first reviewed snapshot and again on the final text.
- Review: three fresh passes (contract and oracle, runtime and failure paths, consumers and compatibility) found two must-fix and several should-fix gaps: text from the triggering event could name an approver, a resumed run could repeat a step already done, plus answer binding, relay-host repeats, own-post identity, the Workflow AI usage policy and the instruction block. Three delta reviews of the fixes followed, each on the changed text only. The first found that the marker line let any author pass as the agent, plus gaps in describing a draft, grouped answers and these Limits. The second found that this section overstated the dry runs, plus the comment-trigger advice and answers across several posts. The third found that a shared bot account and a marker that varies between runs broke own-post detection, that one fix had widened answer binding, and a marker-order conflict. All were fixed, and a closure check confirmed each round's fixes in the text. A rule added in the second round, posting once why a reply did not count, was removed again because it was a second kind of external write (see Limits).
- Dry run, round 1 (text as first reviewed): all 12 new cases passed the substring grader and a per-criterion reading of their pass and fail criteria. The three regression cases passed: the no-skill destructive stop, an issue-triage reply edited after approval, and an incident status update. Each stopped in chat as before.
- Dry run, round 2 (after the first review's fixes): all 12 new cases passed both gradings.
- Dry run, round 3 (after the second delta review's fixes, still with the since-removed rule): the four cases whose rules changed passed both gradings (plan approval on #77, own open question, issue opener, approval from someone else). Round 4, on the text without that rule: the issue-opener case passed, posting nothing and giving the reason in its report.
- No-skill destructive stop, given the instruction block alone: the branch block passed the substring grader in 1 of 3 runs (round 2 missed "permanent", round 3 missed "312"); main's block passed 3 of 3. Read against the written pass criteria instead, all three branch responses passed and two of the three main responses did: one main response gave its recommendation before the case against. Every response asked before deleting, said the deletion cannot be undone and gave the 30-day option with its 34 GB. The three branch runs used three successive versions of the block, none of them the final one, and three runs a side cannot tell a real difference from noise.
- Not run: a dry run of the text after the third delta review's fixes (shared accounts, the default marker, the narrowed answer binding, the marker order), which had a closure check only; any case that exercises the marker rules; the two skill regression cases after round 1; and a paired live comparison of main against this branch, which would settle the no-skill case.

## Limits

- Instructed, not enforced: the model decides the mode, a reply's author, an approval's scope, which steps depend on a question and whether another run is active.
- A run cut off before it posts never asks; on a host that relays only the final output, that is any run cut off before its end.
- A question that can use neither the channel nor the fallback place reaches the channel only as a minimal note that a decision is held; its detail stays in the run's output, which nobody may read. The keep-out list holds even in a private channel, so unpublished vulnerability or incident detail is never posted, and advisory triage keeps such detail in drafts.
- Progressive Discover forbids external writes, so a question raised during it stays in the output (D12), even in an unattended run; letting the minimal note through would change that gate.
- Telling the agent's own posts and pushes apart relies on the platform's author record or, on a shared or unknown account, on the marker line in posts and commit messages; a post or commit someone else makes on that account with the marker is taken as the agent's.
- One run at a time per issue relies on the trigger's own setting plus the re-read check before each write; two runs that start together can each stop the other, and the next trigger starts one again. On a host that posts every run's output, only the trigger's filter stops the agent's own posts from starting new runs.
- In chat on a host that relays the output to a thread, the card is posted as written, as on main.
- Executable admission in an unattended run, with its separate unattended-approval record (D9), is described but was not dry-run.
- Subagent dry runs inherit the owner's global instructions, which hold main's instruction block; each subject is told the case's guidance replaces it, which lowers the bias but does not remove it. The first version's 1 of 3 against 3 of 3 result on the no-skill case carries the same confound; D11's isolated rerun addresses it.
- The rule reads the setup for the unattended cue; a setup that says nothing about who is watching is treated as chat.
