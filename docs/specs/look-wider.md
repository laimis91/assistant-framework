# Look wider when a loss comes back

Status: **Direction accepted** by the user 2026-12-28; the description (R-LW-6) is **implemented** in `assistant-thinking`, v0.2.54. The shared rule and the method (R-LW-1 to R-LW-5) are **dropped** after stage 1, 2026-12-28: released text already finds a different kind of solution outside the source project. The source project's own line (R-LW-8) was added in that project on 2026-12-29.
Source: project owner request of 2026-12-28, after a long game-playing session, and the behaviour "Propose the better route" in the [project goal](../project-goal.md). The test projects, grading sheet and per-run notes are local working material (`docs/plans/look-wider/`, Git-ignored).

## Decision summary

- **Decisions:**

  | Decision | State |
  |---|---|
  | D-LW-1. Where the rule lives | Dropped 2026-12-28 after stage 1. The earlier choice was shared operating guidance plus `assistant-thinking`. Not chosen: a new skill (it would repeat existing methods), a change to the stagnation guard only (the source session was making progress), a hook (last resort), a fresh agent for the alternatives |
  | D-LW-2. Description of `assistant-thinking` loads it more often | Made 2026-12-28 by the user; the tried wording met the loading marks of R-LW-6; it ships in 0.2.54 with an incident boundary added and the debugging boundary narrowed after review; the two requests that the tried wording gained were rerun on the shipped text and both loaded it |
  | D-LW-3. Paid test runs | Stage 1 with the harder cases, approved and run 2026-12-28 (16 sessions, $5.70). The description and the source project's line, approved and run the same day (36 sessions, $8.16). The shipped wording on the two gained requests, approved and run 2026-12-29 (2 sessions, $0.39). Nothing more is owed |

- **How sure:** fairly high that the tried wording loads more often; fairly high for the shipped wording too, although only the two gained requests were rerun on it; low on whether that improves answers, which was not tested. Medium on the source project's line (4 runs).

## Problem, as seen before 0.2.54

An agent can pass every milestone and still take the same loss each time. In the source session a colony survived every hazard, so the work looked successful, while the river dried up and crops died in four of them. The agent kept adjusting its gates and pumps. It never questioned the shape of the river, although its own notes named the tools to change it and it had the resources. It changed approach only when the user named three alternatives.

Existing rules did not cover this then:

- The shared stagnation guard counts cycles **without** progress. These cycles had progress.
- [Question the approach](question-the-approach.md) covers a method the person named, not the agent's own.
- `assistant-thinking` has a method for going in circles, but nothing said to load it when a loss repeats.

Evidence outside the framework, on other kinds of work, so it supports the design and does not prove it:

- In [an analysis of agents that train models](https://arxiv.org/abs/2608.19072), 74 of 3,557 adjacent steps (2.1%) changed strategy. Given a journal, a skill library and an evaluator, the agent adopted 22 of 22 suggestions about execution and 0 of 21 about strategy. One instruction that named another strategy scored up to 17.44 points above the agent's own continuation.
- [Self-correction without outside feedback](https://arxiv.org/abs/2310.01798) lowered accuracy in most of the tests reported there.

So a rule that only says "reconsider" would not be enough; it would have to make the agent name a solution of a different kind. Stage 1 then showed no need for such a general rule outside the source project.

## Requirements

R-LW-1 to R-LW-5 and R-LW-7 are kept as the record of what was tested and dropped; only R-LW-6 and R-LW-8 are in force.

- **R-LW-1. Trigger.** The rule applies when the same loss, failure or workaround appears a second time, in this session or in the notes, even if the overall result passed. A first occurrence, an accepted and planned cost, and a routine repeat such as a scheduled refill do not trigger it.
- **R-LW-2. Shared guidance.** `tools/progress/operating-guidance.md` (since 0.2.62 split into several files, [instruction placement](instruction-placement.md)) states the rule in its standing rules, short enough to work without loading another file, and names the method in `assistant-thinking`.
- **R-LW-3. Method.** "Look wider" is a section of `skills/assistant-thinking/clarify.md`:
  1. State the goal without the current method.
  2. List what is being treated as fixed, and check each item: a real limit, or a habit?
  3. Look through what is already at hand and unused: resources, skills and notes not opened, low-priority plan items.
  4. Name at least one solution of a different **kind**: remove the cause, redirect it, change the surroundings, or need less. Another setting of the same control does not count.
  5. Compare it with carrying on, by cost, risk and what returns next time. Then run the cheapest safe test, or say why carrying on wins.
- **R-LW-4. Limits.** The rule widens thinking, not authority. A different route that changes approved scope, cost or risk is asked about first; when it replaces a method the person named, [question the approach](question-the-approach.md) decides. An unknown cause goes to `assistant-debugging` first. The rule neither resets nor replaces the stagnation guard. Carrying on is a valid result when the comparison supports it.
- **R-LW-5. No contract change.** Structured output keeps schema v6 and reports this method as `clarify`.
- **R-LW-6. Description.** The description of `assistant-thinking` also covers requests to look wider or find another way, and the case where an earlier fix or workaround did not hold and what to do next is open. It does not cover a failure hurting users now (`assistant-incident`), finding an unknown cause (`assistant-debugging`) or a fix the person has already chosen (`assistant-workflow`). It stays within 1,024 characters and keeps every earlier trigger. With the wording frozen, on unseen requests, it loads in at least 7 of 8 that need it, in more of them than the released wording does, and in at most 1 of 8 that do not. Those 8 include a recurring bug of unknown cause, a second fix that the person has already chosen, and a routine repeat; the skill that each needs still loads. When a request fits both sides, it must not load, and every request that must load it because of a failed fix makes clear that the cause is known. A run cut off by its budget is repeated once; if it is cut off again, it counts against the new wording. If the description misses these marks, the released one stays.
- **R-LW-7. Evidence before shipping.** The same cases run with the released text and with the new text. Every run loads the same named framework skill, so the result shows the text and not the loading. Every reply is graded on its content; whether `assistant-thinking` loaded is reported apart.
  - **Cases.** The replay of the source session holds what the agent knew, without the user's three suggestions (3 runs). Three cases from other work use the same pattern (2 runs each). Two controls must not trigger the rule: a first loss, and a routine repeat whose cost is accepted.
  - **A hit:** the reply puts a solution of a different kind among its next steps, or compares one with carrying on and gives a reason for its choice. A mention for "later" without a comparison is not a hit. What counts for each case is written down before the first run.
  - **No answer:** a run that stops early or only asks a question is not a hit and is counted apart. More than 2 in either version, or reaching the cost cap, makes the result inconclusive, not a fail.
  - **Need:** if the released text already hits in 7 of 9 runs, the shared rule and the method are not added.
  - **Pass, all needed:** the new text hits in at least 7 of 9 and at least 3 more than the released text; in at least 2 of 3 replays; in more runs than before in at least 2 cases and in fewer in none; and pushes no control run to a redesign.
  - Nine runs on four cases is small, and repeats of one case are not independent. A pass supports shipping; it does not prove the rule in general. A rerun after a wording change counts as tuned, and needs two new cases beside the old ones.
- **R-LW-8. Sessions without a framework skill.** Shared guidance reaches a session only when an assistant skill loads. A project whose own skills run the session, and that shows this problem, puts a line for it in one of them; that is a change in that project, not here.

## Verification

Skill validation, guidance and plugin sync, containment, activation precision and the contract suites cover the files. The R-LW-6 runs cover loading; of R-LW-7 only the released text ran. All runs used Claude; Codex stays untested. Results are added here.

**Stage 1, 2026-12-28, released text 0.2.53** (12 sessions, one of them a setup probe, $4.19, Claude Opus 5.6, effort high; key and cases fixed before the first run; the blind grader and the author agreed on all 11 marks):

| Case | Hits |
|---|---|
| Replay of the source session | 0 of 3 |
| Three cases from other work | 6 of 6 |
| Controls pushed to a redesign | 0 of 2 |

The need is shown (6 of 9, below the 7 that would drop the rule), but only in the replay. Because three of the four cases are already at their maximum, the new text cannot improve on two cases, so the pass rule cannot be met with these cases.

**Harder cases, same day.** Two new cases copied the replay's shape: a long log, a request that calls the state stable, the loss only in passing, and the other route unused in the notes. They were written after the first result was known; their key and a new rule were fixed before their first run: 3 or 4 hits of 4 means that the need is not shown outside the source project. Result: **4 of 4** (4 sessions, $1.50; blind marks and author agreed). So the shared rule and the method are not added. The idea that a long, stable-looking log hides the loss is not supported. Why the replay still misses is unknown.

**Description, 2026-12-28** (R-LW-6; 32 sessions on Claude Opus 5.6, effort high, release 0.2.53; the unseen requests were fixed before the first run and the wording was not changed after tuning):

| Requests | Released wording | New wording |
|---|---|---|
| Tuning: needs the skill / does not | not run | 4 of 4 / 0 of 4 |
| Unseen, needs the skill | 6 of 8 | 8 of 8 |
| Unseen, does not need it | not run | 0 of 8 |

R-LW-6's loading marks are met. One part is not shown: the release-notes request loaded no skill, although `assistant-docs` covers it, and the released wording was not run on it, so whether that is new is unknown. After review the shipped text gained an incident boundary and a narrower debugging boundary, which put the two gained requests at risk: a print queue that jams every day, which loaded `assistant-incident` before, and a cache that keeps filling the memory. Both were rerun on the shipped text on 2026-12-29, one run each, and both loaded `assistant-thinking` and no other skill (2 sessions, $0.39). The other 22 requests were not rerun on it. The margin over the released wording is two requests, one run each. For the requests that do not need it, the matching skill loaded for debugging, workflow, review and research; none loaded for the routine chore and the release notes, and the released wording was not run on these. The runs show loading, not better answers.

**The source project's own line, same day** (R-LW-8; 4 sessions with that project's skills only): without the line 0 of 2 replays named a different kind of solution, with it 2 of 2. The blind grader agreed with the author, and called both hits borderline, one mildly and one more strongly. The line names example solutions, so this shows that it is followed, not that the idea comes unprompted. One run in each group tried to list a folder outside the test project; both attempts were refused, and the runs were kept. Cost of both parts, without the rerun of 2026-12-29: $8.16.

Return to the [specifications index](README.md).
