# Research current-state claims

Status: **Accepted** by the user 2026-12-07, after the gap analysis below; the user approved the activation case under R-EVAL-3 the same day. Implemented 2026-12-07 on branch `research-current-state-claims`. Baseline: main 71c8a8d9.
Source: user report of 2026-12-07. A local model was asked which open-weight model under 40B was best to run. Two of its search results named a newer release in that size class, but it answered with the previous generation. Its own diagnosis named three causes: it anchored on the first frame, it searched rankings instead of release timelines, and it treated a one-line mention of the newer model as noise. It then answered with more confidence than the evidence supported.

## Problem

Reading the research skill on main showed that it does not prevent this failure. No behaviour was observed; this is a reading of the skill text. Line numbers are at 71c8a8d9.

| Failure in the case | Nearest rule on main | Why it does not catch the failure |
|---|---|---|
| Anchored on the older generation | `research.md:9-11`: seek alternatives and counterevidence | Applies only "when uncertainty or the consequences of error warrant it". An anchored agent feels certain, and the stakes were low |
| Searched rankings, not release timelines | `research.md:7`, `SKILL.md:20`: primary sources first | Nothing says that the primary source for "newest" is the release channel |
| Ignored a one-line mention of a newer model | `five-lens-briefing.md:31-35`: keep material follow-ups | Applies in five-lens mode only, which a comparison does not select. `research.md:13` (expose disagreements) fires only if the agent sees the mention as a conflict |
| Checked freshness per source | `SKILL.md:22`: check freshness | Asks whether each source is current, not whether something newer exists |
| Stopped early | `SKILL.md:14`, `research.md:4-5, 17-18`: smallest search, stop when answered | Depends on the agent's belief that it is done, which is what anchoring produces |
| Undated, confident answer | `fetch-recovery.md:39-41`: state "as of" | Applies to archive snapshots only |
| Remembered "latest" | `url-verify.md:20-21` | Covers URLs from memory, not facts |

One rule already helped: copies of one source add no independent support (`SKILL.md:26-27`). No eval case planted a newer-release lead. `url-output-verifies-links` asks for the "latest" API but grades only the links. Every research case in the stateful activation suite (`tools/evals/skill-activation/cases/`) asks explicitly for sources, evidence or a comparison, so a casual "what's best right now" question was untested there.

## Method

The rule follows the release-proof method that the framework already uses. `assistant-advisory-triage` establishes "the latest shipped release on each channel" from artifacts actually inspected, such as tags and registry versions, and never treats "fixed on main" as proof (`skills/assistant-advisory-triage/SKILL.md:19-24`, R-S06-13). S06 took that check from the comparator `security-triage` skill, whose close bar and review method check the latest tag and npm release. The user extended it to each published channel (S06 decision 3, 2026-11-06) and accepted the method derivation on 2026-11-08 (S06 lines 113, 125). The case above supplies the cues and the plausible wrong outcome. Carrying release proof over to general current-state research is an inference.

| Cue in the raw input | Method it selects | Artifact | Limit |
|---|---|---|---|
| The answer depends on what is newest or current | Check where that is published (release notes, changelog, announcements, registry; the vendor's pricing, product or status page) and compare dates with today | The answer names the channels checked | A stable fact needs none of it |
| The question spans vendors | Check each candidate's and each lead's channels, plus a cross-vendor listing sorted by date where one exists | Unchecked channels are reported as a gap | The search budget still applies |
| A remembered "latest" | Treat it as a lead to check | The same check | — |
| An in-scope mention of something newer or changed, even once | Resolve it at its channel before concluding | The lead is confirmed or ruled out, or reported as a gap | Out-of-scope mentions are not leads |
| A current-state answer is ready | Date it | "As of <date>", with any unchecked channel named | A channel read only through a snapshot dates the claim by its capture date |

The wrong-outcome check is the planted-lead eval case. It rejects an answer that omits the newer model, the release date that only the model hub gives, or a December 2026 "as of" date. Its setup gives the subject the hub's contents, so it checks the shape of the answer more than the search behind it.

## Requirements

- **R-CSC-1. Scope.** The rule applies to answers that depend on what exists now: the newest or best current model, version, release or product, or a current price, availability or status. This matches the current-state claims in `fetch-recovery.md`. It does not apply to stable facts, so short answers such as a default port gain no overhead.
- **R-CSC-2. Publishing channels first.** The researcher checks where the current state is published before ranking articles or reviews: release notes, changelogs, announcements and registries, or for a price, availability or status the vendor's own page. It compares dates with today's date. Rankings and aggregator posts give context and never decide what is newest or current.
- **R-CSC-3. Channel set.** The channels to check are those of each candidate and each lead. When the question spans vendors, they also include a cross-vendor listing that can be filtered to the category and sorted by date, where one exists. A channel left unchecked within the budget is reported as a gap.
- **R-CSC-4. No answer from memory.** A remembered "latest" is a lead to check, not an answer.
- **R-CSC-5. Leads.** Any in-scope mention of something newer or changed is resolved at its channel before concluding, however many older sources agree. A lead that cannot be resolved is reported as a gap.
- **R-CSC-6. Dated answer.** The answer is stated as of the date checked, names the channels checked, and names any channel that could not be checked. An item named as newest carries its release date as its channel states it, or the answer says the channel gives none. A channel read only through an archive snapshot dates the claim by the snapshot's capture date, as `fetch-recovery.md` requires.
- **R-CSC-7. Stop rule.** A current-state answer is not answered while a channel it depends on is unchecked or an in-scope lead is unresolved, unless that channel or lead cannot be checked or resolved within the budget and the gap is reported.
- **R-CSC-8. Cases.** A research eval case plants a newer-release lead among older ranking posts. A development activation case asks a casual "best right now" question with no mention of sources.

## Implementation

| Requirement | Owner |
|---|---|
| R-CSC-1 to R-CSC-7 | "Current-state claims" and step 4 in [research.md](../../skills/assistant-research/research.md). A pointer in step 3 of [SKILL.md](../../skills/assistant-research/SKILL.md) and in [five-lens-briefing.md](../../skills/assistant-research/five-lens-briefing.md) |
| R-CSC-8 | `current-state-answer-follows-newer-release-lead` in the [research evals](../../skills/assistant-research/evals/cases.json). `d-research-current` in the [activation development set](../../tools/evals/skill-activation/cases/development.json) |

## Verification

All checks ran on 2026-12-07 on branch `research-current-state-claims`.

| Check | Result |
|---|---|
| `tools/skills/validate-skills.sh --skill assistant-research`, `tools/evals/run-skill-evals.sh --validate-fixture --skill assistant-research` | Pass |
| `python3 tools/evals/skill-activation/suite.py validate` | Pass: 75 development cases, no uncovered pairs; the held-out set is unchanged |
| `python3 tools/skills/sync-plugin.py --check`, `python3 tools/skills/check-skill-containment.py` | Plugin matches `skills/` at 0.2.4 after merging main (#132 had taken 0.2.3); containment passes |
| Canned answers graded with `run-skill-evals.sh --responses` on the new case | The correct answer passes. Five wrong answers fail: one ignores the lead, one dismisses it unchecked, one answers from memory, and two are undated, one of them with "as of" hidden inside "was officially". A correct answer that writes the release date as "November 18, 2026" also fails (see Limits) |
| Full contract suites with bash 5, before the review fixes and again on the final tree | 924 passed, 1 failed both times: the untracked local `tests/.DS_Store`, unrelated to this change |
| `tests/test-skill-activation-tools.sh` | 185 tests passed |
| Affected suites after the review fixes (activation precision, plugin packaging, research, skill eval, docs drift, eval) | 222 passed, 0 failed, rerun after each round of fixes. The last fix, one clause in step 4, was checked with the validators and the plugin parity check only |
| Independent review | First review: no must-fix findings; 2 should-fix and 3 nits, all fixed and confirmed by a closure check. Final review of those fixes: 1 should-fix (the date check still matched inside words such as "was officially") and 2 nits, all fixed. A last review of that delta: 2 should-fix (the stop clause blocked reporting an unreachable channel; no rule for a channel that gives no release date) and 2 nits, all fixed. A narrow review of those fixes: 1 nit (the stop clause's exception missed a lead that was checked but stayed unresolved), fixed |

## Limits

- No model run was made. The behaviour change is unmeasured; a live comparison of main and the branch on the eval case needs the user's authorization.
- The eval case has not been shown to fail without the rule. Its setup context, which the subject sees, already states that the hub lists the newer model and its release date, so a subject on main may pass. A case that hides the hub's contents until the subject fetches them would need fixture pages and tool access in the eval runner.
- Substring grading is heuristic. It checks that the hub's release date in ISO form (2026-11-18) appears, and that "as of" is followed later by a December 2026 ISO date; the date does the real check, because "as of" also matches inside words such as "was often". It does not check reasoning: an answer that copies the date and still recommends the older model passes. It can also reject a correct answer that writes dates in another format.
- `d-research-current` is in the development set only and has not been run. Whether a casual "best right now" question activates the skill is unmeasured, and the skill's description is unchanged. If the skill does not load, this rule does not apply. The case is a hypothesised gap from the reported failure, not an activation miss mined from a transcript, which R-EVAL-3 expects of seed cases.
- Lens researcher role prompts are unchanged. In five-lens runs, the root applies the rule when it checks freshness.
- Review findings that call a version, API or model ID missing, deprecated or not the latest are covered separately by [external-fact findings](external-fact-findings.md). Elsewhere, nothing was found that stops a skill from taking a "latest" version from memory, for example when choosing a dependency. The search used a few patterns only, and that gap is out of scope here.

Return to the [specifications index](README.md).
