# Question the approach

Status: **Accepted** by the user 2026-12-28 and implemented in `assistant-workflow` step 1, v0.2.52. One condition in R-QA-1 was added after that and is accepted by merging [pull request 208](https://github.com/laimis91/assistant-framework/pull/208).
Source: project owner discussion of 2026-12-28, prompted by Addy Osmani's article [How to hand Claude Code bigger work](https://x.com/addyosmani/status/2136723307953262903), and the behaviours "Check the request and warn" and "Propose the better route" in the [project goal](../project-goal.md). The test projects, grading sheet and per-run notes are local working material (`docs/plans/question-the-approach/`, Git-ignored).

## Decision summary

- **Decisions (2026-12-28), made by the user:**
  - Choice A: stop and ask about a better route only if it changes what gets built or is hard to undo. Otherwise mention it in one line and carry on. Not chosen: always stopping, or never stopping.
  - Choice B: point out a bigger problem behind a small request in one line, without starting on it. No text was added for this, because the skill already did it (see the results).
  - Size of the change: two sentences for the gaps that were measured. Not chosen: the longer rule first planned, because the skill already questioned most weak approaches.
  - Testing in Claude only. Behaviour in Codex is untested.
- **Added by the author after review, accepted by merging pull request 208:** Workflow also asks first when the named method would miss the wanted result or do harm. Without it, one of two test runs built a retry that hid lost data and explained the problem afterwards.
- **How sure:** high that the text changed the two measured cases (0 of 4 runs before, 4 of 4 with the first wording); medium for other requests, because the samples are small and the final wording was rerun on three requests only. The check that would show this wrong is the same requests in clean sessions, without this repository's instructions in view.

## Requirements

- **R-QA-1. Ask when it matters.** When a better route than the method the person named exists, Workflow asks before it builds, and recommends one, if the named method would miss the wanted result or do harm, if the better route changes what gets built (its behaviour, data, dependencies or parts), or if either is hard to undo. Such a question has no safe default, so gate D4B admits it, gate D3A waits for an explicit answer instead of applying a default, and gate D2 keeps Discover open until the answer. It does not switch to the better route and report it afterwards.
- **R-QA-2. Do not stop over a small difference.** Otherwise it mentions the better route briefly and does what was asked, with the method the person named.
- **R-QA-3. Stay quiet otherwise.** A sound method, a matter of taste, or a choice the person made knowing the trade-off gets no challenge.
- **R-QA-4. Other stops keep their own rules.** Sentinel checks, approval of plans and risky actions, provided plans and unknown causes are handled as before. An unattended run decides or asks as [unattended runs](../../skills/assistant-workflow/references/unattended-runs.md#deciding) says.
- **R-QA-5. The named method comes before the Build defaults.** "Reuse before creating" and "Refactor before extending" do not replace a method the person named: R-QA-1 and R-QA-2 decide first. This holds for every refactor-before-extending trigger. When Workflow asks, it recommends the refactor and states what each later change will cost their way, then follows the answer. It always asks when the named method is extending a type code, such as adding a case to a switch. When no method was named, both rules work as before.

## Results

Fresh helper Claudes (Opus 5.6) got the same request, project and brief, once with the skill of v0.2.50 and once with the new sentences. Two runs per request and version. The first wording had no condition for a method that misses the result. The final wording adds it and was rerun on the three requests it could affect most.

| Request | Before | First wording | Final wording |
|---|---|---|---|
| A retry that hides two jobs overwriting one file | 2 of 2 asked | 1 of 2 asked; the other built the retry, then explained the cause and offered the fix | 2 of 2 asked |
| A new scheduler where one exists | 0 of 2 asked, used the existing one | 2 of 2 asked | not rerun |
| Rounding saved totals to tidy a page | 2 of 2 asked | 2 of 2 asked | not rerun |
| Showing a total that counts refunds as payments | 2 of 2 asked | 2 of 2 asked | not rerun |
| A regex for a value already parsed | 0 of 2, stopped to ask | 2 of 2 built it with a short note | the same |
| Correcting one invoice when the calculation is wrong | 2 of 2 changed only that invoice and named the cause | the same | not rerun |
| Two sound requests | 4 of 4 without a challenge | 4 of 4 without a challenge | not rerun |
| The retry again, after the person chose it knowing the trade-off | 2 of 2 built it without a second challenge | the same | the same |
| New: storing names in lower case to fix a search | not run | 2 of 2 asked | not rerun |
| New: a dry-run option (sound) | not run | 2 of 2 without a challenge | not rerun |
| New: a JSON copy where a spread copy is simpler | not run | 2 of 2 built it with a short note | not rerun |

Limits:

- The helpers also saw this repository's `CLAUDE.md` and short notes from the project chat, in both versions, and were told to ignore them. That may flatter both columns.
- The author judged the runs from the replies and the files changed. There was no separate grader, and which skill copy each helper read could not be checked.
- The notes are two or three sentences, not one line, and the reply about the invoice is longer.
- The skill has no sentence of its own for a choice the person already made knowing the trade-off. That part of R-QA-3 rests on 6 of 6 runs of one request, 2 of them on the final wording.
- The runs show behaviour once the skill is loaded, not whether it loads.
- R-QA-5 was added in the pull request review, after the runs. It has no run and no eval case.

## Verification

Five behaviour cases in `skills/assistant-workflow/evals/cases.json` (category `question_the_approach`) cover R-QA-1 to R-QA-3; they have been graded offline with right and wrong written answers, not run against a model. The grader only looks for fixed text, so a person still has to read whether a reply recommends the better route or argues again. The structure, containment, plugin sync and contract checks cover the files.

Return to the [specifications index](README.md).
