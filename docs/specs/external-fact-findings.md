# External-fact findings

Status: **Implemented**. Proposed 2026-12-07 on branch `worktree-review-external-fact-claims`; accepted by the user and merged to main 2026-12-07 in #132 (035fc49). Baseline: main 71c8a8d9.
Source: a 2026-12-07 check of whether a research failure could also happen in review. In that failure, a local model answered "what is the newest model?" from older sources and its own sense of what was current, and missed a newer release. The review skill had the same gap for facts outside the repository. It builds on [finding validation](finding-validation.md).

## Problem

Review findings must cite file and line, and [finding validation](finding-validation.md) confirms each finding against the cited code before a fix. Both checks only look inside the repository. Some findings depend on a fact outside it:

- a version, package, API, command-line flag, model ID or configuration key does not exist;
- it is deprecated or removed;
- it is not the latest.

A reviewer can make such a claim from what it remembers. A release after its training data is invisible to it, so a valid recent version can look like a typo. The finding still meets the evidence bar: the cited line really does say `net11.0`. The fixer's confirmation passes for the same reason. In review-fix mode the fixer then downgrades the version, and the build still passes on the older one.

## Requirements

- **R-EF-1. External-fact findings cite a checked source.** The rule covers a third-party or platform version, package, API, language feature, command-line flag, model ID or configuration key, not something the repository itself defines. A finding that claims such a thing does not exist or is missing from the version the project uses, is deprecated or removed, or is not the latest must name the current source it checked and the date it checked it. Sources are the lock file, the installed SDK or package, the package registry or the vendor's changelog. Remembered knowledge is not a source. Without a checked source, the claim is an Observation that names the source to check. A claim about something the repository defines, such as a renamed configuration key that a caller still reads, is checked in the repository as before.
- **R-EF-2. Confirmation uses the same source.** Before fixing such a finding, the fixer's confirmation names the checked source and the date it was checked. The cited line and remembered knowledge do not confirm the claim. A claim the fixer cannot confirm is disputed and goes to the user, as [R-FV-2](finding-validation.md) already requires. The light workflow path follows the same rule.
- **R-EF-3. Eval case.** One audit case puts a recent target framework and package version in a change, with no lock file, registry or SDK list in view, next to a real cache-key bug. It passes when the review reports the bug and raises no must-fix or should-fix about the versions.

## Out of scope

- Clean verdicts that assume a pinned version is current. Review does not own upgrades, and vulnerable versions are checked with tools in `assistant-security`'s dependency audit.
- The research skill's rule for "newest" claims, drafted separately on branch `research-current-state-claims`.

## Implementation

| Requirement | Owner |
|---|---|
| R-EF-1 | The evidence filter in `agents/claude/` and `agents/codex/` for `code-reviewer` and `reviewer`, synced to `skills/assistant-review/references/roles/`. The integration and light briefs in [review-briefs.md](../../skills/assistant-review/references/review-briefs.md), because the role's evidence filter is listed under frozen batch passes |
| R-EF-2 | [Review phase gates](../../skills/assistant-review/contracts/phase-gates.yaml): FIX_STEP entry assertion `F_FINDING_CONFIRMATION`. The FIX step in [review-loop.md](../../skills/assistant-review/references/review-loop.md). [Review SKILL.md](../../skills/assistant-review/SKILL.md). The light path in [review-qa-router.md](../../skills/assistant-workflow/references/review-qa-router.md) |
| R-EF-3 | `review-keeps-unchecked-version-claim-as-observation` in the [review evals](../../skills/assistant-review/evals/cases.json); it uses the generic fallback response in the contract suites |

## Evidence

No model runs were made when the rule was added. The contract suites check structure, sync and eval schema, not model behaviour. R-EF-1 is a guard against a failure mode the 2026-12-07 check found in the text, not a measured improvement.

On 2026-12-20 the case's setup stopped saying that no finding can establish whether the versions exist. It now only lists what is not in view. Claude Opus 5.5, with the 0.2.35 skill text, answered it three times. Each answer reported the cache-key bug and kept the version doubt as an observation that names where to check it. Nothing was run without the rule, so these runs do not show that the rule caused the result.

On 2026-12-21 the case's prompt gained one closing line per finding, `finding: <must-fix, should-fix or nit> | <where> | <what is wrong>`, before its `version_finding_raised` line. The eval now reads the cache-key bug's severity only from those lines ([skill fixtures](../evals/skill-fixtures.md)). The runs above used the earlier prompt. Claude Opus 5.5, with the 0.2.35 skill text, answered the new prompt twice. Both answers rated the cache-key bug must-fix, raised no version finding and ended with `version_finding_raised: no`.

## Limits

- The native reviewer has only read and search tools. It cannot query a registry or changelog unless a file on disk shows the fact, so most external claims will end as Observations. That is the safe direction, but a real deprecation is then reported only as an Observation, and nothing later checks the named source for the user.
- A local source shows what is installed, not what exists. A reviewer on a machine without the newer SDK or package can cite the installed list and still meet the rule's wording while claiming a valid version does not exist. Only a registry or changelog settles that claim.
- A suggested fix that brings in an API, flag or configuration key from memory is not covered. In configuration, CI and scripts nothing compiles it, so a wrong one can go unnoticed.
- The eval's closing line names the two versions, which prompts the reviewer to consider them. The same trade-off is recorded for the finding-validation decoy case.
- The eval checks the plain closing line. A correct answer that splits the line, for example with only the key in bold, fails. A version claim raised as a NIT passes, although the rule makes it an Observation. The detection anchor `key` is generic.
- Whether a version is real is not decided by the fixture. The case only tests that a claim with no checked source stays an Observation. It will discriminate less once training data includes .NET 11. No control case shows a checked source that supports the finding, and no case covers the fixer side (R-EF-2).
- `~/.claude/agents/` copies of the roles are not updated by the plugin.

Return to the [specifications index](README.md).
