# Review round scope

Status: **Accepted** by the user 2026-12-30 and implemented in `assistant-review` and `assistant-workflow`, v0.2.58.

## Decision summary

- **Decisions** (user, 2026-12-30):
  - After two reviews of the whole change, what the last round found decides how large the next one is.
  - After two smaller rounds in a row that found only should-fix points, the review stops and the open points go to the person.
  - The wording was tried on a model before it was built into the skills.
- **How sure**: high that a review follows the rule for its next step in a small, clear case (12 of 12 test sessions). Medium that the smaller rounds find enough: that was only replayed on three past pull requests. Unknown for ordinary program code, for Codex and for the effect on time and cost, which was not measured.

## Problem

`assistant-review` reviewed the whole change again after every fix, with the full number of reviewers, until a round came back clean. On changes to skill text that took up to 19 rounds. About half of what the later rounds found had been caused by the fixes of the rounds before.

## What decides the next round

| What the last round found, or what happened since | Before 0.2.58 | Since 0.2.58 |
|---|---|---|
| Round 1 found something | Whole round | Whole round |
| Round 2 or later found a must-fix | Whole round | Whole round |
| A whole round stayed incomplete | Whole round | Whole round |
| A fix changed an interface used outside the change, needed a newly approved plan, or came from QA | Whole round | Whole round |
| Something else changed the source, such as a merge | Whole round | Whole round |
| Only should-fix points | Whole round | Changes-only round: one new reviewer |
| The second changes-only round in a row found only should-fix points | Whole round | Stop, and hand the points to the person |
| Nothing | Done | Done |

```mermaid
flowchart TD
  A[Round 1: whole change] -->|fixes| B[Round 2: whole change]
  B -->|must-fix or a wide change| B
  B -->|only should-fix| C[Changes-only round: one new reviewer]
  C -->|must-fix or a wide change| B
  C -->|only should-fix, first in a row| C
  C -->|only should-fix, second in a row| D[Hand the open points over]
  B -->|nothing| E[Done]
  C -->|nothing| E
```

## Requirements

- **R-RR-1. Two whole rounds first.** A review-fix starts with two complete whole rounds, one of the change and one after its fixes, unless the first finds nothing to fix. A whole round has every reviewer planned for the size of the change, and a closure check after a fix. Light reviews, plan reviews and audits keep their own rules.
- **R-RR-2. What brings a whole round.** The whole change is reviewed again when the last round, of either kind, found a must-fix; when the last whole round was incomplete; when a fix changed an interface that something outside the change uses, needed a newly approved plan or came from QA; when anything else changed the source; or when the person asks for it. "Outside the change" means a file that the last whole round did not list and that used the interface before the fix.
- **R-RR-3. The changes-only round.** When only should-fix points were found, one newly created reviewer checks that every finding fixed so far is closed, and reviews what changed since the last whole round and what that touches. The security reviewer joins when one is needed. A round that ends incomplete does not count: what it found is fixed first and decides the next round as usual, and when it found nothing another one replaces it.
- **R-RR-4. The end.** After two complete changes-only rounds in a row that found only should-fix points, editing stops, also when one of the points is disputed. The points of the second one go to the person, with the statement that the review ended before it came back clean. The person can have them fixed, ask for a whole round, or accept them. In an unattended run the points go in the pull request description, which says that the review did not pass. The result is `HAS_REMAINING_ITEMS`, also after the person accepts the points, so a Workflow task ends with remaining items and not as complete. A should-fix that was put off with a reason already ended that way before.
- **R-RR-5. Never with a must-fix open.** This limit never ends a review while a must-fix is open. The shared guard against repeated work without progress and the stop for a disputed finding are unchanged, and can still end one.
- **R-RR-6. The record shows it.** A changes-only round declares `topology.fix_review`, names the whole round it stands on (`base_batch_id`) and lists that round's files (`base_scope_manifest`). A file that did not change since keeps the coverage of the whole round; every other one is assigned to the new reviewer. The review's own fixes leave a complete whole round valid as that base. Any other change, such as a merge, voids the last whole round: the batch of a finished one is marked `invalidated`, and the rest of its record stays as it was; one that ended incomplete stays `incomplete`. An earlier complete whole round still counts toward the two of R-RR-1. The eval grader rejects a record in which a changes-only round had no right to run, one of the two whole rounds it rests on lacks a planned reviewer or its closure check, a changed file was not read, or a finding of an earlier round is missing from its coverage. "Limits" names what a record cannot show, and what the grader does then.
- **R-RR-7. The rule survives a cut.** It stands in `assistant-review`'s `SKILL.md` before byte 8,000, and the packaging check names it (R-MP-26 in [plugin marketplace packaging](plugin-marketplace-packaging.md)).

This loosens what a complete review needs, so the review contract is 12.0 and the workflow contract 20.0, each with a migration note. Records of 10.0 and 11.0 stay valid as records. A Workflow task that is resumed with a review result saved under 11.0 runs that review again, as after every change of the review version.

## Evidence

The late rounds of three pull requests were replayed: #209, #211 and #212, all changes to skill text. An agent that was not told the expected answer classified the 107 defects that rounds from the third on led to fixing:

| | Defects | With this rule, if the same ones had come up |
|---|---|---|
| Already there before round 3 | 52 | 7 in front of the one reviewer in rounds 3 and 4, 45 left unfound |
| Caused by an earlier fix | 55 | 7 in front of that reviewer; 11 to 16 left unfound; the other 32 to 37 would mostly not exist, because the fixes that caused them would not have been made |

- **The trade.** The rule gives up small defects for an end to the rounds. 36 of the 45 came up only from round 5 on, and 13 of those 36 could cause wrong behaviour. None of the 107 is recorded as a must-fix, but the ratings of two of the three pull requests are lost. Whole rounds did not find everything either: after 19 rounds on #211 a separate review still rated four points should-fix.
- **Why must-fix findings always bring a whole round.** In #166 a must-fix turned up in rounds 2, 3 and 4. Under this rule each of them leads to a whole round.
- **Why the trigger is an interface, not "the design or the contract".** The first wording fits all 27 fix rounds of the three pull requests, because every one touched a contract file or a requirement. None of them is recorded as one that the built wording fits; scripts, tools and the cloud sessions were not checked for it.
- **The test.** A small booking service with a review record was prepared in five states, and a new session was asked to go on with the review. Only its next step was judged.

  | State | Sessions | Result |
  |---|---|---|
  | Only should-fix points in round 2, old wording | 2 | 2 started a whole round |
  | The same, new wording | 3 | 3 started one reviewer, with the changes and all fixed findings |
  | A must-fix in round 2 | 3 | 3 started a whole round |
  | The second changes-only round found a should-fix | 2 | 2 stopped and handed it over |
  | The second changes-only round found a must-fix | 2 | 2 fixed it and started a whole round |
  | A fix changed a function that another file calls | 2 | 2 started a whole round |

## Limits

- The test ran on Claude Opus 5.6 only, and no session was followed through several rounds. It does not show whether smaller rounds find enough. The contract fields of R-RR-6 were added after it.
- The replay assumes that the same defects would have come up in the same order.
- No comparison of time or cost was made. The rule only starts fewer reviewers.
- The grader checks review records in the evals. In real work nothing but the instructions holds a session to the rule.
- A record keeps one severity for a fixed finding, the highest one up to its last fix. When its reports differ in severity, the grader counts the highest one in every round that reported it. So it can reject a correct history, or accept a round after the limit that nobody asked for.
- A record keeps only the last fix of a finding. When a finding is fixed again later, the record no longer shows the first fix. For that finding the grader asks no round up to the last fix for a closure check, and does not question a reason there that says that nothing was fixed.
- A reviewer that did not finish leaves no finding in the coverage ledger. When several unfinished rounds used the same name for that reviewer, the record does not show which of them reported a finding. The grader then counts it only in the round that it was fixed after, so it can accept a changes-only round that had no right to run.
- A record does not say when a merge happened. The grader accepts a finished whole round marked `invalidated`, and a changes-only round on it, when a whole round follows. It rejects them when none follows, also when the merge came after the changes-only round and the review ended with open points.
- A record does not say whether a fix changed an interface, so the grader accepts a whole round where a changes-only round would have been enough.
- It was not decided here whether plan reviews need a similar limit.

## Verification

- Records of 49 allowed and 65 forbidden review histories, built by `tests/p0-p4/lib/review-round-records.py` and graded in `tests/p0-p4/review-loop-cap-contracts.sh`. The rules stand in `tools/evals/lib/review-rounds.rb`, and the kinds of a round with one reviewer in `review-round-kinds.json` beside it. During the build 60 conditions of the grader that these records rely on were switched off, one at a time, and each time at least one history was graded wrongly.
- The same suite checks that the eval fixtures accept a sound plan of a changes-only round and reject eight unsound ones.
- Five cases in the [review evals](../../skills/assistant-review/evals/cases.json), one per tested state, graded offline and not run on a model in this form.

Return to the [specifications index](README.md).
