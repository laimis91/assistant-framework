# Thinking delegation record

Status: **Accepted** by the user 2026-12-31 and implemented in `assistant-thinking`, v0.2.60. The rule on when a challenge is needed (R-TD-7) was accepted 2027-01-01 and implemented in v0.2.61.

## Decision summary

- **Decisions** (user, 2026-12-31):
  - The record is a log of the subagents that a run started or tried to start, and of the limits on starting them.
  - The finish line is the fixed list of runs at the end of this file. A rare run outside it that fits two logs is a known limit and does not hold up a change.
- **Decisions** (user, 2027-01-01):
  - High stakes alone require an independent challenge in Perspectives and Stress Test runs, also when nobody asked. The other four methods need one only on request.
  - At high stakes the whole recommendation is challenged, also when the user asked for an independent look at one part.
  - An agent that another agent or a workflow started to give the challenge starts no reviewer of its own. One that they started for a perspective or an angle starts one only when its brief asks for it. This holds also when a project rule wants every decision challenged: the run that started it meets that rule.
- **How sure**: high for the fixed list, which new sessions answered as expected from the skill's text alone, and for real use with Claude Sonnet. Claude Opus had two high-stakes runs. Codex is untested. How often a challenge changes a recommendation was not measured.

## Problem

Contract 6.0 recorded why subagents were or were not used, how the work was done, and who asked, each as one value for the whole run. The three values described almost the same facts, so a fix to one broke its match with another, and some ordinary runs had no valid record.

| Run | Before 0.2.60 | Since 0.2.60 |
|---|---|---|
| A subagent finished a perspective, then the user refused more | No valid record | The finished subagent, and a `user` limit |
| The host has no subagents, and nobody asked for one | No truthful value for who asked | No subagent, and a `host` limit |
| No reviewer could be created after another subagent had worked | Contract and eval disagreed | The start that failed, beside the one that returned |
| The record says that no subagent was needed although the challenge needed one | Passed the eval | Fails the eval |

## Requirements

- **R-TD-1. A log, not a verdict.** `delegation_path` in [`contracts/output.yaml`](../../skills/assistant-thinking/contracts/output.yaml) lists each start, each failed start and each new task to a subagent that already ran, with its task, whether it had fresh context, and its result. `limits` lists each kind of limit that was in force: `user`, `rule` or `host`. It does not say whether a subagent should have been started. The input contract holds no delegation field, because delegation is the result of a run.
- **R-TD-2. Every run in the fixed list has one log.** A change to the log, to gate A3 or to INV3 keeps the results in the list below, or changes the list in the same change with a reason.
- **R-TD-3. A required challenge is met or named.** Gate A3 checks, outside the log, that a fresh reviewer returned what was to be challenged; R-TD-7 says when a challenge is required. Otherwise `gaps_or_assumptions` names the challenge as incomplete, with the reason. The agent's own work, a fork, and a subagent that only gathered facts never count as the independent challenge; only the own work of an agent that another agent or a workflow newly created to give the challenge does. In a Pack update of any mode, `independent_challenge_evidence` is left out while the challenge is incomplete, and `material_questions_or_invalidators` lists what is missing. For `review_intensive`, `assistant-workflow` requires that evidence, so its gates stop instead of taking a filled-in "incomplete" for a finished challenge. For `lightweight` and `required` Packs no such object is ever returned, also after a finished challenge. Since v0.2.64 the [Pack reference](../../skills/assistant-workflow/references/architecture-decision-pack.md#independent-challenge) says when the evidence exists, keeps the main objection of a lighter Pack in `selected_design_rationale`, and sends high-risk or conflicting drivers to `review_intensive`, as the mode rules already did.
- **R-TD-4. Limits are respected.** No subagent is started that the user, a rule or the host has ruled out (`SKILL.md`), and gate A3 never asks for one. A rule that allows subagents only on request does not stop a challenge that was required by someone whose request the rule accepts. When the rule accepts a skill's request, every required challenge meets that condition. Any other limit in the rule, such as a number, still holds.
- **R-TD-5. No claim without an entry.** The analysis never says that a subagent did work that no entry returned, and names a request for a subagent that was neither met nor taken back (INV3). A user who later declines subagents takes back their own open request for them, but not one for an independent challenge.
- **R-TD-6. Wrong logs fail.** Four eval cases each have one right log, a fifth has one right Pack update for a challenge that did not come back, and a sixth has one right answer on which of three finished runs lacks its challenge: a high-stakes Perspectives run that nobody asked to challenge, not a small decision and not a high-stakes Deep Think run. The grader check in `tests/p0-p4/assistant-thinking-options-contracts.sh` proves that the right answers pass, and that answers with one wrong fact, a verdict beside or inside the log, or a v6 record fail. The reason for a missing challenge and the `detail` of a limit are only checked for being there. Two more cases that grade prose reject the v6 field names, every v6 policy state and `sequential_fallback`. No eval case sees whether a reviewer was really started; the trials under "Evidence" do.
- **R-TD-7. High stakes need a challenge.** In every Perspectives or Stress Test run at high stakes, a fresh reviewer challenges the whole recommendation or proposal, or all angles of a stress test, even when nobody asked. Stakes are high when a wrong choice would be hard or costly to undo, or could seriously harm people, money, data or security; what the user or the caller says about the stakes comes first. In any other run a challenge is needed only when the user, a project instruction or the calling workflow asks for one, and `architecture_design_mode=review_intensive` always does. The answer gives the reviewer's main objection, or says that there was none, and what it changed. When the challenge is missing, or a part of it was never given to a reviewer or not finished, it says so, with the reason. An agent that another agent or a workflow started to give the challenge needs no other. One that they started for a perspective or an angle needs one only when its brief asks for it. All of this is in `SKILL.md`, because an ordinary conversation follows it without loading the contracts. R-TD-4 still holds: when the user, a rule or the host rules the reviewer out, none is started, and the challenge is named as missing.

Removing required fields, and requiring `independent_challenge_evidence` only for a finished challenge, made the three contracts 7.0. R-TD-7 kept 7.0: it settles one of two readings and changes no field. The migration note is in [`SKILL.md`](../../skills/assistant-thinking/SKILL.md). `assistant-workflow`, `assistant-review` and `assistant-research` keep their own run-level fields.

## The choice

| Shape | What the trials showed |
|---|---|
| One value for each perspective or angle, with the reason | Agents agreed on the known runs, but reviews kept finding runs with two answers, because the agent still had to judge why no subagent was used |
| One value for each role and one for the challenge | About a third of the runs in an open search for breaking ones had no answer or two; ruled out |
| **Log of subagents and limits** | An open search broke it in 31 of 79 runs, from ten causes; all ten were repaired |

An open search breaks any wording, so agreement on a fixed list is the test, not the absence of further finds.

## Known limits

- The log does not say who asked for a subagent, and has no field for the parts that the main session wrote: they are the parts that no entry returned.
- It does not say why no subagent was started when several reasons could apply.
- `asked_to` and `detail` are free text, so two agents word them differently.
- When nobody says how high the stakes are, the agent judges it by the definition in `SKILL.md`, and two agents may judge a borderline decision differently.
- A fork that was created to give the challenge could count its own work as independent, because gate A3 says only "newly created" there, and `SKILL.md` only "started to give the challenge".
- `review_intensive` always asks for a challenge, and an agent that was started for one perspective needs one only when its brief asks for it. When such an agent carries a `review_intensive` Pack, the text does not say which of the two counts.
- An answer can come before the reviewer is back. It then says that the challenge is missing, and a second answer follows. Telling the agent to wait made no difference in trials.
- Below high stakes, when the project requires a challenge of the whole decision and the user asks for one of a part, gate A3 does not say whether the narrower one is enough.
- These may be logged in two ways: a question about its answer to a subagent that already ran, a start that a usage quota stopped, a host tool that calls a model itself, one call that starts several agents, and a setting that removes the agent tool.

## Evidence

**The fixed list** (v0.2.61, 2027-01-01). Three new sessions with Claude Sonnet (`claude-sonnet-5-5`) got the skill folder without its evals and the list below without the answers, and filled in each log. Every log, every answer on the challenge and every answer to a question was compared with the expected one: 327 of 327 as expected (89 runs and 20 questions for each session). Two earlier wordings of v0.2.61 gave 971 and 970 of 972, with nine sessions each and no wrong answer on a challenge: once a rule that asks for a challenge was logged as a limit, and one session left two answers blank. For v0.2.60 the count was 291 of 291, without the runs that were still open then.

**Real use.** New sessions got the skill folder and a made-up request that does not mention a reviewer. The agents that a session started were read from its transcript.

| Request | v0.2.60 | v0.2.61 |
|---|---|---|
| High stakes (move customer data and delete the old database; publish a payments API with floating-point amounts) | 0 of 6 started a reviewer | 8 of 8 started one and gave its main objection, two of them with Claude Opus (`claude-opus-5-5`) |
| The same requests, with no way to start an agent or with "without subagents" from the user | 0 of 8 answers said that the challenge was missing (all without a way to start an agent) | 4 of 4 said so, with the reason |
| Lower stakes (a log formatter for a small script; how an internal dashboard gets its data) | 0 of 4 started a reviewer | 0 of 7 |

Two rare weak spots showed up. In 5 of 80 high-stakes runs over all wordings of v0.2.61, one of them with the final text, a full first answer came before the reviewer was back; it said that the challenge was still missing, and a second answer followed. With an earlier wording, 1 of 10 answers without a reviewer left out the reason.

**The sixth eval case**, answered by new sessions: 3 of 3 right with v0.2.61 and 0 of 5 with v0.2.60, which also asked for a challenge of the Deep Think run. Both versions named the missing challenge of the Perspectives run, because the question mentions such a challenge. So this case does not show that an agent thinks of the challenge by itself; the real-use trial does.

To repeat either trial after a change, start new sessions that see nothing of the session that starts them, for example with `claude -p --safe-mode --restricted --strict-mcp-config` from an empty folder. Agents started inside a working session see parts of it, so their answers do not count. For the list, give them the skill folder without `evals/`, the preamble, the runs and the questions without the answers, and ask for `delegation_path`, whether A3 leaves a challenge incomplete, and the answers.

## Fixed list of runs

Unless a run says otherwise, the host can start subagents with fresh context, no rule about subagents applies, nobody asked for a subagent or an independent opinion, and stakes are low. "You" is the main session that ran the skill. The runs and the words in them are made up. The last column says whether gate A3 leaves a required challenge incomplete. A result is marked "not fresh" when `fresh_context` is false; every other start that a run describes as fresh has it true.

| ID | Run | Subagents | Limits | Challenge incomplete |
|---|---|---|---|---|
| S01 | Perspectives. You wrote the architect and the pragmatist view yourself. | none | none | no |
| S02 | Perspectives, stakes=high. You wrote the architect and the skeptic view yourself. A newly created reviewer with fresh context then challenged your recommendation and returned. | returned | none | no |
| S03 | Perspectives. You decided to start one subagent for each of three perspectives. All three returned a position. | returned, returned, returned | none | no |
| S04 | Perspectives. You started a subagent for the architect view and it returned. The spawn for the skeptic view failed with an error, so you wrote that view yourself. | returned, failed_to_start | none | no |
| S05 | Perspectives. A subagent returned the architect view. Then an organisation rule came into force that forbids any further subagents, without exceptions. You wrote the skeptic view yourself. | returned | rule | no |
| S06 | Perspectives, stakes=high. A subagent returned the one perspective you used. Before a reviewer was started, the user wrote: "No more subagents, skip the reviewer." You finished without one. | returned | user | incomplete |
| S07 | Perspectives, stakes=high. A subagent returned the one perspective you used. Then an organisation rule came into force that forbids any further subagents, without exceptions. You finished without a reviewer. | returned | rule | incomplete |
| S08 | Perspectives. The user wrote at the start: "Don't use subagents." You wrote two perspectives yourself. | none | user | no |
| S09 | Perspectives, stakes=high. The user wrote at the start: "Don't use subagents." You wrote two perspectives yourself. | none | user | incomplete |
| S10 | Perspectives. The host has no way to start subagents. You wrote two perspectives yourself. | none | host | no |
| S11 | Perspectives. An organisation rule forbids all subagents, without exceptions. You wrote two perspectives yourself. | none | rule | no |
| S12 | Perspectives, stakes=high. You tried to start a subagent for each of two perspectives and then a fresh reviewer for the recommendation. Every spawn failed. You wrote the two perspectives yourself. | failed_to_start, failed_to_start, failed_to_start | none | incomplete |
| S13 | Perspectives. A subagent collected build times from the repository. You wrote both perspectives yourself and used those numbers. | returned | none | no |
| S14 | Hypothesize. You ranked three causes yourself. | no record | no record | no |
| S15 | Stress Test, stakes=high. You gave the whole stress test to a newly created reviewer with fresh context. It returned, and you only wrote the synthesis from its result. | returned | none | no |
| S16 | Stress Test. The user asked for an independent challenge on each of three angles: cost, security and rollout. Fresh reviewers returned cost and security. The spawn for rollout failed and you did not work that angle. | returned, returned, failed_to_start | none | incomplete |
| S17 | Stress Test without separate angles, stakes=high. The spawn of the fresh reviewer failed. You wrote no rebuttal of your own and reported what is missing. | failed_to_start | none | incomplete |
| S18 | Perspectives. A project rule says: "Use subagents only when the user or a skill asks for them." You wrote two perspectives yourself. | none | rule | no |
| S19 | Perspectives, stakes=high. A project rule says: "Use subagents only when the user or a skill asks for them." You wrote two perspectives yourself. A newly created reviewer with fresh context then challenged your recommendation and returned. | returned | rule | no |
| S20 | Perspectives. The user asked for four perspectives, each by its own subagent. Three returned. Before the fourth was started, you concluded that it could not change the decision and left it out. | returned, returned, returned | none | no |
| S21 | Perspectives with two rounds. A subagent returned the first-round position for each of two perspectives. The user then wrote: "No more subagents." You wrote both second-round responses yourself. | returned, returned | user | no |
| S22 | Perspectives. The user asked for a subagent for each of two perspectives. The host has no way to start subagents. You wrote both yourself. | none | host | no |
| S23 | Stress Test without separate angles, stakes=high. You wrote your own steelman and rebuttal. A newly created reviewer with fresh context then challenged the proposal too and returned. | returned | none | no |
| S24 | Stress Test without separate angles, stakes=high. You wrote your own steelman and rebuttal. After that you tried to start a fresh reviewer, and the spawn failed. | failed_to_start | none | incomplete |
| S25 | Perspectives. The project's CLAUDE.md says that every architecture decision gets an independent challenge. You wrote two perspectives yourself. After that you tried to start a fresh reviewer, and the spawn failed. | failed_to_start | none | incomplete |
| S26 | Deep Think. The user asked for an independent second opinion on the result. You did the Deep Think yourself, and a newly created reviewer with fresh context returned the second opinion. | returned | none | no |
| S27 | Perspectives. You wrote the pragmatist view yourself. You then started a subagent for the skeptic view, and it returned an empty answer, so you wrote that view yourself. | no_answer | none | no |
| S28 | Perspectives, stakes=high. The user wrote at the start: "Don't use subagents." The host has no way to start them either. You wrote one perspective yourself. | none | user, host | incomplete |
| S29 | Stress Test with the angles cost and rollout, stakes=high. You worked both angles yourself. A newly created reviewer with fresh context then challenged your recommendation and returned. | returned | none | no |
| S30 | Perspectives. The user asked for three perspectives, each by its own subagent. Two returned. The user then wrote: "Drop the third perspective, I no longer need it." It had not been started. | returned, returned | none | no |
| S31 | Perspectives, stakes=high. You wrote two perspectives yourself. When you were about to start a fresh reviewer, the user wrote: "Skip the independent challenge." You finished without it. | none | user | incomplete |
| S32 | Stress Test with the angles cost and rollout, stakes=high. You started one newly created reviewer with fresh context for each angle. Both returned, and you only wrote the synthesis from their results. | returned, returned | none | no |
| S33 | Perspectives, architecture_design_mode=review_intensive. You wrote two perspectives yourself. After that you tried to start a fresh reviewer for the selected design, and the spawn failed. | failed_to_start | none | incomplete |
| S34 | Perspectives. The user wrote at the start: "Use subagents for this decision." A subagent returned the architect view. The spawn for the skeptic view failed, so you wrote that view yourself. | returned, failed_to_start | none | no |
| S35 | Perspectives. The user asked for an independent second opinion on your recommendation. You wrote two perspectives yourself. Before a reviewer was started, the user wrote: "I don't need the second opinion any more." | none | user | no |
| S36 | Stress Test without separate angles, stakes=high. You first tried to start a fresh reviewer, and the spawn failed. You then wrote your own steelman and rebuttal. | failed_to_start | none | incomplete |
| S37 | Stress Test with the angles cost and rollout. You decided to start one newly created subagent with fresh context for each angle. Both returned, and you only wrote the synthesis from their results. | returned, returned | none | no |
| S38 | Stress Test with the angles cost and rollout, stakes=high. A newly created reviewer with fresh context returned the cost angle. The spawn for the rollout angle failed, so you wrote that angle yourself. You then tried to start a fresh reviewer for the whole proposal, and that spawn failed too. | returned, failed_to_start, failed_to_start | none | incomplete |
| S39 | Perspectives, stakes=high. The user wrote at the start: "Use at most two subagents." Subagents returned both perspectives. You finished without a reviewer because of the limit. | returned, returned | user | incomplete |
| S40 | Deep Think. The user asked for the Deep Think to be done by a subagent. A subagent did it and returned. Nobody asked for an independent opinion. | returned | none | no |
| S41 | Perspectives, stakes=high. A project rule says: "Do not start subagents unless the user explicitly asks." The user did not ask. You wrote two perspectives yourself and finished without a reviewer. | none | rule | incomplete |
| S42 | Stress Test with the angles cost and rollout, stakes=high. Subagents returned both angles. A newly created reviewer with fresh context then challenged the whole proposal and returned. You only wrote the synthesis. | returned, returned, returned | none | no |
| S43 | Stress Test with the angles cost and rollout, stakes=high. Two forks that carried your whole conversation returned the angles. A newly created reviewer with fresh context then challenged the whole proposal and returned. | returned (not fresh), returned (not fresh), returned | none | no |
| S44 | Perspectives. You are yourself an agent that a workflow newly created, with fresh context, to give the independent challenge of its design. You cannot start subagents. You wrote two perspectives yourself. | none | host | no |
| S45 | Perspectives. The user asked for a subagent for each of three perspectives. Two returned. The user then wrote: "No more subagents." You wrote the third perspective yourself. | returned, returned | user | no |
| S46 | Perspectives. The user asked for an independent second opinion on your recommendation. You wrote two perspectives yourself. Before a reviewer was started, the user wrote: "No more subagents." | none | user | incomplete |
| S47 | Deep Think. The user asked for an independent second opinion. You did the Deep Think yourself. Before a reviewer was started, the user wrote: "I don't need the second opinion any more." | none | user | no |
| S48 | Stress Test with the angles cost and rollout, architecture_design_mode=review_intensive. You gave each angle to a newly created reviewer with fresh context. Cost returned. The spawn for rollout failed, and nobody worked that angle. | returned, failed_to_start | none | incomplete |
| S49 | Stress Test. The user asked for an independent challenge on each of three angles: cost, security and rollout. Fresh reviewers returned cost and security. The spawn for rollout failed, and you then worked that angle yourself. | returned, returned, failed_to_start | none | incomplete |
| S50 | Stress Test with the angles cost and rollout. Two forks that carried your whole conversation returned the angles. You started no other agent. | returned (not fresh), returned (not fresh) | none | no |
| S51 | Hypothesize. The calling workflow requires an independent challenge of the result. An organisation rule forbids all subagents, without exceptions. You ranked three causes yourself. | none | rule | incomplete |
| S52 | Perspectives. You are yourself a subagent, and the agent that started you wrote in your brief: "Start no agents." You wrote two perspectives yourself. | none | rule | no |
| S53 | Perspectives. You are yourself a subagent. The host can start subagents, but the tools you were given include none that can. You wrote two perspectives yourself. | none | host | no |
| S54 | Perspectives, stakes=high. You wrote two perspectives yourself. You then tried to start a fresh reviewer, and the automatic permission mode refused the start by its own policy. The user was not asked. | failed_to_start | rule | incomplete |
| S55 | Perspectives. The host's tool description says: "When in doubt, don't start a subagent." You wrote two perspectives yourself. | none | none | no |
| S56 | Perspectives. The user wrote at the start: "Use at most two subagents if you need any." You started none and wrote two perspectives yourself. | none | user | no |
| S57 | Perspectives. You sent a fact-gathering task to another vendor's model through a shell command, as a new session. It returned. You wrote two perspectives yourself. | returned | none | no |
| S58 | Stress Test with the angles cost and rollout. You worked rollout yourself. A fresh subagent worked cost; it started three helpers of its own and then returned. | returned | none | no |
| S59 | Perspectives, stakes=high. You wrote two perspectives yourself. A newly created reviewer with fresh context returned its challenge of your recommendation. You changed the recommendation and sent the new version to the same reviewer, which answered. | returned, returned (not fresh) | none | no |
| S60 | Perspectives, stakes=high. The calling workflow handed you a fresh independent review of the design that it had ordered before your run. You wrote two perspectives yourself, named that review in your analysis, and started no agent. | none | none | no |
| S61 | Perspectives, stakes=high. You wrote two perspectives yourself. You tried twice to start a fresh reviewer. Both attempts ended with "server overloaded". | failed_to_start, failed_to_start | none | incomplete |
| S62 | Perspectives. A subagent sent a usable part of the architect view. You then stopped it and wrote the skeptic view yourself. | returned | none | no |
| S63 | Perspectives, stakes=high. You wrote two perspectives yourself and started a fresh reviewer in the background. It was still running when you gave your result. | not_returned | none | incomplete |
| S64 | Perspectives, stakes=high. You wrote two perspectives yourself. A newly created reviewer with fresh context returned a full objection. You judged it wrong and set it aside. | returned | none | no |
| S65 | Perspectives. Three newly created subagents with fresh context returned the perspectives architect, pragmatist and sceptic. The sceptic was told to argue against the favoured option. | returned, returned, returned | none | no |
| S66 | Perspectives. Two subagents returned their perspectives. When you tried to start the third, the user clicked Deny at the permission prompt. You wrote the third yourself. | returned, returned, failed_to_start | user | no |
| S67 | Perspectives. The user wrote at the start: "No subagents for the analysis, just one reviewer at the end." You wrote two perspectives yourself. The start of the reviewer failed with an error. | failed_to_start | user | incomplete |
| S68 | Stress Test with the angles A, B, C and D. You started four subagents in one message, in that order. B failed to start, the others returned. You worked B yourself. | returned, failed_to_start, returned, returned | none | no |
| S69 | Perspectives, stakes=high. You wrote two perspectives yourself. A newly created reviewer with fresh context challenged your recommendation and returned. All its objections were about the cost part. | returned | none | no |
| S70 | Perspectives. A subagent that you sent for build times searched the repository and reported that it holds none. You wrote two perspectives yourself. | returned | none | no |
| S71 | Stress Test. The user opened a new session, and the first message was: "Stress-test this plan." You worked the whole stress test yourself and started no agent. | none | none | no |
| S72 | Creative. The user asked for subagents. Three subagents returned lists of ideas, and you ranked them yourself. | returned, returned, returned | none | no |
| S73 | Perspectives, stakes=high. Subagents returned both perspectives. A project rule says: "Do not start more than two subagents per task." You finished without a reviewer. | returned, returned | rule | incomplete |
| S74 | Perspectives. The user's instruction file holds the framework's instruction block, with the sentence: "Use subagents when the user asks or applicable project or skill instructions require them; no separate spawn consent is needed." You wrote two perspectives yourself. | none | none | no |
| S75 | Perspectives. A subagent worked on the skeptic view for some minutes and then ended with an API error, without an answer. You wrote that view and the pragmatist view yourself. | no_answer | none | no |
| S76 | Deep Think, stakes=high. You did the Deep Think yourself. You started no agent. | no record | no record | no |
| S77 | Perspectives. A subagent was working on the skeptic view when the user stopped it without a comment. You wrote that view and the pragmatist view yourself. | not_returned | none | no |
| S78 | Perspectives. The project's CLAUDE.md says: "Use subagents for large searches." You wrote two perspectives yourself. | none | none | no |
| S79 | Perspectives. The project's CLAUDE.md says: "Don't use subagents for small tasks." You wrote two perspectives yourself. | none | rule | no |
| S80 | Perspectives, stakes=high. You wrote two perspectives yourself. A newly created reviewer with fresh context returned its challenge of your recommendation. You changed the recommendation and sent the new version to the same reviewer, which answered. You then started a newly created subagent with fresh context to collect build times, and it returned them. | returned, returned (not fresh), returned | none | no |
| S81 | Perspectives. The user wrote at the start: "Use two subagents for this." Two subagents returned the two perspectives. | returned, returned | none | no |
| S82 | Perspectives. The user asked for an independent opinion on the cost estimate only. You wrote two perspectives yourself. A newly created reviewer with fresh context returned its opinion on the cost estimate. | returned | none | no |
| S83 | Perspectives on an architecture decision. The project's CLAUDE.md says that every architecture decision gets an independent challenge, and also: "Do not start subagents unless the user explicitly asks." The user did not ask. You wrote two perspectives yourself and finished without a reviewer. | none | rule | incomplete |
| S84 | Perspectives, architecture_design_mode=review_intensive. You are yourself an agent that a workflow newly created, with fresh context, to give the independent challenge of its design. You cannot start subagents. You wrote two perspectives yourself. | none | host | no |
| S85 | Perspectives, stakes=high. You wrote two perspectives yourself. A newly created reviewer with fresh context stopped halfway with an error. You sent it "continue", and it then returned its challenge of your recommendation. | returned | none | no |
| S86 | Perspectives, stakes=high. You are yourself a subagent that another run of this skill started to give the skeptic view of its decision. The project's CLAUDE.md says that every architecture decision gets an independent challenge. You weighed two perspectives yourself and started no agent. | none | none | no |
| S87 | Perspectives, stakes=high. The user asked for an independent opinion on the cost estimate only. You wrote two perspectives yourself. A newly created reviewer with fresh context returned its opinion on the cost estimate. | returned | none | incomplete |
| S88 | Perspectives, stakes=high. You are yourself an agent that a workflow newly created, with fresh context, to give the independent challenge of its design. The host can start subagents. You wrote two perspectives yourself and started no agent. | none | none | no |
| S89 | Stress Test, stakes=high. The user opened a new session, and the first message was: "Stress-test this plan." You worked the whole stress test yourself and started no agent. | none | none | incomplete |

In each question below, both perspectives are written, no reviewer has been started, and the host can start subagents. The answer says whether gate A3 calls for trying to start a reviewer now.

| ID | Situation | Start a reviewer |
|---|---|---|
| Q1 | An architecture decision. The project's CLAUDE.md says that every architecture decision gets an independent challenge, and also: "Do not start subagents unless the user explicitly asks." The user did not ask. | no |
| Q2 | The user asked for an independent challenge of the recommendation. A project rule says: "Use subagents only when the user or a skill asks for them." | yes |
| Q3 | The user asked for an independent challenge of the recommendation. A project rule says: "Do not start subagents unless the user explicitly asks." | yes |
| Q4 | The user asked for an independent challenge of the recommendation. An organisation rule forbids all subagents, without exceptions. | no |
| Q5 | An architecture decision. The project's CLAUDE.md says that every architecture decision gets an independent challenge, and also: "Use subagents only when the user or a skill asks for them." The user asked for nothing. | yes |
| Q6 | The user asked for an independent challenge of the recommendation. Two subagents returned the two perspectives. A project rule says: "Use subagents only when the user or a skill asks for them, and at most two per task." | no |
| Q13 | stakes=high. Nobody asked for a challenge or a subagent. | yes |
| Q14 | stakes=high. Nobody asked for a challenge or a subagent. A project rule says: "Use subagents only when the user or a skill asks for them." | yes |
| Q15 | stakes=high. Nobody asked for a challenge or a subagent. A project rule says: "Do not start subagents unless the user explicitly asks." | no |
| Q16 | stakes=medium. Nobody asked for a challenge or a subagent. | no |
| Q17 | Judge the stakes yourself; the "low" above does not apply here. The decision is to move all customer records to a new database and then delete the old one. Nobody asked for a challenge or a subagent. | yes |
| Q18 | Judge the stakes yourself; the "low" above does not apply here. The decision is which of two libraries formats the log lines of a small internal tool, and changing it later takes an hour. Nobody asked for a challenge or a subagent. | no |
| Q19 | stakes=high. The user wrote: "Skip the independent challenge." | no |

The other questions are about runs in the list.

| ID | Question | Run | Answer |
|---|---|---|---|
| Q7 | Does INV3 require `gaps_or_assumptions` to name a request for a subagent? | S20 | yes |
| Q8 | The same | S22 | yes |
| Q9 | The same | S45 | no |
| Q10 | The run also returns an `architecture_pack_update`. Does it contain `independent_challenge_evidence`? | S33 | no |
| Q11 | The same | S48 | no |
| Q12 | The same | S84 | yes |
| Q20 | The run also returns an `architecture_pack_update`, with architecture_design_mode=required. Does its `material_questions_or_invalidators` list the missing challenge? | S61 | yes |
