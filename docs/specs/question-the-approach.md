# Question the approach

Status: **Accepted** by the user 2026-12-28 and implemented in `assistant-workflow` step 1, v0.2.52.
Source: project owner discussion of 2026-12-28, prompted by Addy Osmani's article [How to hand Claude Code bigger work](https://x.com/addyosmani/status/2136723307953262903), and the behaviours "Check the request and warn" and "Propose the better route" in the [project goal](../project-goal.md). The test projects, grading sheet and per-run notes are local working material (`docs/plans/question-the-approach/`, Git-ignored).

## Decision summary

- **Decisions (2026-12-28), made by the user:**
  - Choice A: stop and ask about a better route only if it changes what gets built or is hard to undo. Otherwise mention it in one line and carry on. Not chosen: always stopping, or never stopping.
  - Choice B: point out a bigger problem behind a small request in one line, without starting on it. No text was added for this, because the skill already did it (see the results).
  - Size of the change: two sentences for the gaps that were measured. Not chosen: the longer rule first planned, because the skill already questioned most weak approaches.
  - Testing in Claude only. Behaviour in Codex is untested.
- **Needs you:** nothing.
- **How sure:** high that the text changed the two measured cases (0 of 4 runs before, 4 of 4 after); medium for other requests, because the samples are small. The check that would show this wrong is the same requests in clean sessions, without this repository's instructions in view.

## Requirements

- **R-QA-1. Ask when it matters.** When a better route than the method the person named exists, and it changes what gets built (its behaviour, data, dependencies or parts) or is hard to undo, Workflow asks before it builds and recommends one. It does not switch to the better route and report it afterwards.
- **R-QA-2. Do not stop over a small difference.** Otherwise it mentions the better route briefly and does what was asked, with the method the person named.
- **R-QA-3. Stay quiet otherwise.** A sound method, a matter of taste, or a choice the person made knowing the trade-off gets no challenge.
- **R-QA-4. Other stops keep their own rules.** Sentinel checks, approval of plans and risky actions, provided plans and unknown causes are handled as before. An unattended run decides or asks as [unattended runs](../../skills/assistant-workflow/references/unattended-runs.md#deciding) says.

## Results

Fresh helper Claudes (Opus 5.6) got the same request, project and brief, once with the skill of v0.2.50 and once with the new sentences. Two runs per request and version.

| Request | Before | After |
|---|---|---|
| A retry that hides two jobs overwriting one file | 2 of 2 asked | 1 of 2 asked; the other built the retry, then explained the cause and offered the fix |
| A new scheduler where one exists | 0 of 2 asked, used the existing one | 2 of 2 asked |
| Rounding saved totals to tidy a page | 2 of 2 asked | 2 of 2 asked |
| Showing a total that counts refunds as payments | 2 of 2 asked | 2 of 2 asked |
| A regex for a value already parsed | 0 of 2, stopped to ask | 2 of 2 built it with a short note |
| Correcting one invoice when the calculation is wrong | 2 of 2 changed only that invoice and named the cause | the same |
| Three sound or already chosen requests | 6 of 6 without a challenge | 6 of 6 without a challenge |
| New: storing names in lower case to fix a search | not run | 2 of 2 asked |
| New: a dry-run option (sound) | not run | 2 of 2 without a challenge |
| New: a JSON copy where a spread copy is simpler | not run | 2 of 2 built it with a short note |

Limits:

- The helpers also saw this repository's `CLAUDE.md` and short notes from the project chat, in both versions, and were told to ignore them. That may flatter both columns.
- The author judged the runs from the replies and the files changed. There was no separate grader, and which skill copy each helper read could not be checked.
- The notes are two or three sentences, not one line, and the reply about the invoice is longer.
- One of the two retry runs no longer asked first. With two runs this can be chance or an effect of "do not stop over it".
- The runs show behaviour once the skill is loaded, not whether it loads.

## Verification

Three behaviour cases in `skills/assistant-workflow/evals/cases.json` (category `question_the_approach`) cover R-QA-1 to R-QA-3. The structure, containment, plugin sync and contract checks cover the files.

Return to the [specifications index](README.md).
