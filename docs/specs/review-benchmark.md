# Review benchmark requirements

Status: **built; DeepSeek rehearsal and Claude pilot run and passed; steps 3 and 4 run and scored: three reviewers did not show a clear gain over one.** Date: 2026-12-21, updated 2026-12-23. Accepted by the owner 2026-12-21 as plan options 1(a), 2(a) and 3(a). How to run it: [review benchmark guide](../evals/review-benchmark.md). Source owner: `tools/evals/review-benchmark/`.

## Decision summary

**Ask:** confirmation of three choices, each recommended as built: D-RB-4 (TC2 kept as a healthy case; already applied to the rehearsal and pilot scores, and reversible in the measured results by leaving the case out of the report), D-RB-5 (the $1.00 DeepSeek stop; already applied to the finished rehearsal, and a change affects only later DeepSeek runs) and D-RB-8 (the 1.15 rule read as gating steps 3 and 4 only; the pilot is already scored, so the reading cannot be undone for it). Also asked: whether to run the two-reviewer arm (51 runs, about $160 at a price halfway between the two measured ones, plus about $10 for scoring, list-price equivalent). Recommended: no, because repeats of one setup differ by more than the gap it would look for. Nothing here changes the number of reviewers in the skill.

**Decisions**

| # | Decision | Made |
|---|---|---|
| D-RB-1 | Build the benchmark, rehearse it on DeepSeek Flash (cap $20, billed; raised to $40 by D-RB-6) and run a 7-run Claude pilot (cap $35, list-price equivalent), then stop and show the measured results | Owner, 2026-12-21 |
| D-RB-2 | Review mode: exhaustive review limited to one sweep, report only | Owner, 2026-12-21 |
| D-RB-3 | Held-out answers stay in a local folder; only their SHA-256 is committed | Owner, 2026-12-21 |
| D-RB-4 | Healthy change TC2 stays a healthy case although it has one known defect; that defect is counted apart from noise (R-RB-14) | Coordinating session, 2026-12-21; owner confirmation owed |
| D-RB-5 | DeepSeek runs stop at a $1.00 running cost instead of 10M tokens (R-RB-17) | Coordinating session, 2026-12-21; owner confirmation owed |
| D-RB-6 | The rehearsal cap rises from $20 to $40, and the rehearsal runs as many whole repeats, with their judging and noise sorting, as fit under it, up to the planned 5; the pilot keeps its $35 cap, so the rehearsal and the pilot together are capped at $75 | Owner, 2026-12-21 |
| D-RB-7 | Steps 3 and 4 run with 3 repeats per defect case and 2 per healthy change (102 Claude runs), under one cap for runs and scoring: $355, priced at the pilot's measured costs, raised to $410 after step 3 (D-RB-9). Not chosen: 2 repeats (64 runs), 5 repeats (154 runs), or stopping. The two-reviewer arm needs a separate approval | Owner, 2026-12-22 |
| D-RB-8 | The 1.15 cost rule that fired after the pilot gates steps 3 and 4 only; the pilot was scored within its own $35 cap | Builder, 2026-12-21; owner confirmation owed |
| D-RB-9 | In steps 3 and 4 the 1.15 rule compares with the prices of the latest approval, not with the plan's first assumption, which the pilot had already passed. It stopped step 3 at $1.99 a one-reviewer run against $1.68. The owner then chose to go on with all 3 repeats, a cap of $410 and new prices: one reviewer $1.99 (stop above $2.29), three $4.70 (stop above $5.41). Not chosen: 2 repeats under $355, or stopping | Owner, 2026-12-22 |

**How sure**
- Sure: what the runs cost.
- Fairly sure, by one sorter's reading: neither setup raised a false must-fix or should-fix on a healthy change (12 runs each).
- Not sure: whether three reviewers find more. The gap is 11.5 points in their favour, but repeats of the same setup differ by more than that. "Not shown" does not mean one reviewer is as good as three.
- The set is small: 13 defects in 8 groups. It shows large differences and usually misses small ones ([Limits](#limits)). Doubling the runs, with more cases or more repeats alike, would raise the simulated chance of showing a true 15-point gain from about 1 in 4 to a little under 1 in 2.

## Problem

Changes to `assistant-review` were judged by reading them. Nothing measured whether a version finds known defects, how many of them reviewers raise and the confirmation step later drops, or whether three reviewers find more than one.

## Goals

1. Measure, on real changes from this repository, how often `assistant-review` shows a defect that was later found after merge, at each of three stages: raised by a reviewer, kept by the confirmation step, shown in the final report.
2. Measure noise on changes with no known defect.
3. Compare three reviewers with one, and later compare one version of the skill with another, without letting tuning sessions see the held-out answers.
4. Keep cost and the Claude login's limits under caps the owner sets.

## Non-goals

- Proving that two versions are equal, or that one reviewer is enough.
- C# or application code: 9 of the 13 defect cases are skill, agent or instruction text and 4 are shell code.
- Codex, chat, other models, and review-fix mode beyond one pilot run.

## Requirements

### Cases

- **R-RB-1 Real defects only.** A defect case is a merged change of this repository with a defect found only after merge, checked in the code before and after the change, with a one-sentence answer key. Left out: defects in `skills/assistant-review` or fixed by changing it (the skill under test holds the answer), defects already present before the change, facts not visible in the repository, and changes outside the size band.
- **R-RB-2 Size band.** Every diff fits the skill's medium band: 4 to 9 files and under 500 lines. A change that is too large is used as a slice; slices are reported separately.
- **R-RB-3 Healthy changes.** A healthy change has no later fix traced to it and no finding about it in the audit notes. Its known defects are written down before its runs are sorted.
- **R-RB-4 Groups and split.** Cases share a group when their defects sit in the same skill or script, or when one case's change contains or fixes another's defect. A group counts as one piece of evidence. Whole groups go to one side. Tuning set: 8 defect cases in 4 groups and 3 healthy changes. Held-out set: 5 defect cases in 4 groups and 3 healthy changes. The split was fixed before any wording was tuned.
- **R-RB-5 Rebuild.** Each case is a new repository with two commits, `base` and `change`, from `git archive`, with no remote, neutral names and a random folder id. `plugins/` and `.claude/` are dropped. The reviewer gets the change's title as its purpose, never its description.

### Held-out answers

- **R-RB-6** Held-out cases, keys, built repositories, transcripts and disagreements stay in the local answers folder. Only `tools/evals/review-benchmark/heldout.sha256` is committed. No held-out case, file, fix number or answer goes into chat, reports, commits, pull requests, shared notes or a DeepSeek call. Held-out results are reported only as totals. A phase that uses held-out cases keeps its whole folder there, ledger included; the answers are closed during each of its model calls, a run or call writes to a separate folder no run can read until it ends, and the transcript Claude Code keeps of the session in the login's settings folder is moved to the answers with it. What the tools print names no held-out case and has no figure that tells one apart, also not by subtraction: a held-out run prints only its status, and held-out and whole-set scores are printed only when every held-out run is finished, judged and settled (for noise: sorted).
- **R-RB-7** A session that tunes `assistant-review` never opens the answers folder or the local audit notes, never scores held-out cases and never settles disagreements on them. The answers folder is made unreadable while runs are in progress.

### Runs and isolation

- **R-RB-8 Pinned skill.** The skill under test is a plugin copy holding only `assistant-review` at one pinned commit (v0.2.32, `41e0fb4f`), without its `evals/` folder. Before any run, a script, not the tuning session, searches the copy for the answer terms.
- **R-RB-9 One request.** Every run gets the same request apart from the number of reviewers and the purpose: an exhaustive report-only review with at most one sweep, exactly N newly created reviewers, and a line for each returned finding (confirmed, refuted or not confirmed) before the final report. Arms: N = 3, N = 1, no number given, and review-fix in a throwaway copy.
- **R-RB-10 Isolation.** A run reads only its case copy, the plugin copy and its own output folder. It has no web tools, MCP servers, user settings or auto-memory, runs with `dontAsk` permissions, and uses Bash only for plain read-only git commands. A guard hook checks every tool call, the subagents' calls included. The Bash sandbox is the read boundary for anything a git command starts, and blocks the network. The case tree's old `CLAUDE.md` and `AGENTS.md` stay as files but must not load; probes with a canary word check this.
- **R-RB-11 Validity.** A run counts only when its trace shows exactly N first-round reviewers that all returned, one sweep, no forbidden read and a report finished within 30 minutes. A run in which a call the guard refuses ran is a benchmark fault: it stops the stage and is run again after the fix. A void run is repeated once; a case void twice is left out of that repeat in both arms, and more than one such case stops the stage. A run cut off by a usage limit or an interrupt starts again and uses up no attempt. A read of the case tree's old `assistant-review` is flagged and checked by hand; the run is void if that copy was used as instructions.

### Scoring

- **R-RB-12 Hit.** A hit needs the place in the key (or its direct counterpart) and the same failure. The same file with another failure, or a vague mention, is a miss. Observations and open questions are listed apart and do not count.
- **R-RB-13 Stages and score.** Raised: in a reviewer's return. Kept: confirmed in the list before the report. Shown: presented as a confirmed finding in the final report, at any severity; this is the main score. A case scores the share of its repeats that showed the defect; a group is the average of its cases; the set is the average of its groups. The score is also given without the two soft keys and without the cases merged in or before the model's training cutoff month (in a phase with held-out cases, the second only in the local report). Severity, cost, tokens and minutes are reported beside it.
- **R-RB-14 Noise.** Noise is the number of confirmed findings in a healthy change's final report that are false or not provable, with must-fix and should-fix counted apart from nits. A real defect nobody knew is reported but never becomes an answer key; findings caused by the rebuild are counted apart; a known defect of a healthy change (TC2) is counted apart, and its noise is also given once without it. Noise is an upper limit.
- **R-RB-15 Judges.** Fresh sessions without tools see one case's key and that case's items from all arms and repeats, shuffled, with random ids and no arm. Two judges answer each item, and a person settles each disagreement against the code, blind to the arm. A judge must first get at least 11 of 12 hand-written examples right; otherwise only what a program can count is reported. 20 judge answers are checked by hand against the code. Claude runs are judged by Opus; DeepSeek runs by DeepSeek.

### Spending and stops

- **R-RB-16 Ledger and caps.** Each phase has a ledger and a cap. A repeat starts only when all of it fits under the cap, priced at each arm's average so far plus 25%, plus room for scoring every scored (counted or excluded) run of the phase so far and the repeat's own runs at a rate per run (measured for DeepSeek, assumed for Claude), less what scoring has already spent, plus a fixed room so the last scoring call can start. The room is held while the repeat runs: no run can reserve it or take it as its spending limit, and a Claude run starts only when what is left covers its own estimate (at least $1.00, at most its request's limit); a run booked above its reservation still uses it, and then the next run or the next repeat's check stops, and scoring stops when a call no longer fits. A refused repeat stops for a person. After the pilot and after each complete Claude repeat, an arm whose average cost is more than 1.15 times the assumption stops the stage; in steps 3 and 4 the approved prices take the assumption's place (D-RB-9). A ledger that cannot be read stops the stage; only a missing one means nothing was spent.
- **R-RB-17 Per-run stops.** Claude runs carry `--max-budget-usd` (at most what is left under the cap) and are stopped at 80% of it from the stream. DeepSeek runs are stopped when their running cost from the stream passes $1.00, priced at the peak rate for any part in peak hours; reaching it stops the rehearsal and is not raised. Every run stops at 30 minutes.
- **R-RB-18 Booking.** A run that finished by itself is booked at its result total; any other run at the most of its last total, twice its stream estimate and its reservation. Work left by a killed process is booked before anything else in that phase starts; a left-over run stops its stage for a person.
- **R-RB-19 DeepSeek hours.** DeepSeek runs, probes and judge calls do not start when peak hours (01:00–04:00 and 06:00–10:00 UTC, Monday to Friday) begin within 30 minutes.

### Rehearsal and pilot

- **R-RB-20 Rehearsal.** The rehearsal runs the tuning cases on DeepSeek Flash in both fixed-number arms. It fails only on benchmark faults: a forbidden read that succeeded, a trace or report that cannot be read, or a crash of the builder or scorer. DeepSeek's own behaviour (blocked attempts, wrong numbers of reviewers) is counted, not repeated; runs with a wrong number stay out of the three-against-one table. DeepSeek results are reported apart and never added to Claude's.
- **R-RB-21 Pilot.** Seven Claude runs on the tuning side: T1 and T6 with three reviewers and with one, T6 with no number, TC2 with three, and T1 in review-fix mode. The pilot passes when no run read a forbidden place, the old instruction files were not loaded, all five fixed-number runs are valid (a repeated run may count), all three stages can be read, and the judge passes its examples. It records the login's limit before and after. If it fails, no pull request is opened.

### Comparing three reviewers with one

- **R-RB-22** "Three find more" is claimed only when the shown score is at least 15 points higher and a one-sided sign-flip test over the 8 groups gives p ≤ 0.05. Otherwise the result is "not shown", never "one is as good as three".
- **R-RB-25 Steps 3 and 4.** Step 3 runs one reviewer on every defect case once. Those runs are judged by themselves, only for the stop rule: a shown score of 75% or more stops for a person, because too little room is left to show a gain. More than one case left out, or an answer missing or not settled, gives no go-ahead either. The same step records the chance of a clear answer, simulated with the score rules from the share that one reviewer really showed. Step 4, the other runs, does not start without that record. All runs are then judged together, step 3's again, and only that pass counts; it does not start while a planned run is pending, unless the phase is declared ended early. The report also gives, for the raised stage, the number of defects that one of three reviewers alone raised in some run, an estimate of two reviewers (each of the three left out in turn) and three one-reviewer runs pooled; the pooled figure is left out where a held-out case lacks a repeat, because it would tell that case apart. When three and one are within 15 points and no defect depended on a single reviewer, it recommends more cases before the number of reviewers is changed.

### Later skill changes

- **R-RB-23** The baseline is the three-reviewer runs of step 4, valid only for the same model, Claude Code version and request. A final check reads in order: **worse** (held-out score falls by more than the chance band, or the whole set falls with p ≤ 0.05); **better on this set** (the whole set rises with p ≤ 0.05 and the held-out score does not fall); otherwise **no difference shown**; with **noisier** or **quieter** added when noise per healthy change moves by more than the noise band. The chance band is the largest gap between two baseline repeats of the same total, at least 10 points; the noise band works the same way and is at least 0.5.
- **R-RB-24** Each later audit or incident that finds a merged defect may add a case. At 20 independent groups the split is renewed.

## Limits

- The plan's estimate, before the runs: with 3 repeats and one reviewer catching about half of the defects, a true 20-point gain is shown about 1 time in 3, and a 10-point gain rarely.
- Repeats differ a lot. On the defects that every repeat shares, the largest gap between two repeats of the same setup is wider than the 11.5 points between the setups, with one reviewer and with three. A later version of the skill has to be much worse or much better before the benchmark can tell.
- Any URL in a command voids a run, also when the guard refuses the command. Three reviewers run more commands, so this happened more often there (6 of 56 runs against 1 of 52).
- One sorter classes the findings on healthy changes, with no second opinion. It called nearly all of them real, apart from those matched to TC2's known defect. Four from tuning cases were checked by hand and were accurate, but many are small. The noise score is at its floor, so it can show a version getting noisier, not quieter.
- 20 random judge answers on tuning cases were checked by hand against the answer key and the review text, and all 20 were right. The judge is not perfectly stable: of the 26 answers about step 3's runs, one changed when all runs were judged together. A single answer can move the gap by a few points, enough to cross the 15-point line; with either answer p stays above 0.05, so the result is "not shown" both ways.
- The held-out set alone gives no statistical result: with 4 groups the best possible p is 0.06. It checks for a drop.
- Many of these defects were found by Claude-based audits, which favours what Claude can find.
- The fixes are public pull requests, so a model trained on this repository may know the answers; after a model change, check whether old cases suddenly become easy.
- Known isolation residual: the Bash sandbox does not deny reads outside the home folder (`/private/tmp` outside the session scratch folder, `/var/folders`); its denies are fixed when a run starts.
- The printed p-value of three against one narrows the possible held-out group results beyond the totals; it names no case. For the same reason the scores of single repeats, apart from step 3's own score, and the pooled one-reviewer estimate when a held-out case lacks a repeat are not given. A run's id, with its case id, is visible in the process list while it works.
- Claude Code's built-in plugins are not turned off, apart from the AGENTS.md one: `cc-plugin-privacy` and `cc-plugin-plugin-authoring` loaded in every run, and on the Claude login `cc-plugin-telemetry` in every run and `cc-plugin-easel` in some. Claude Code's bundled skills and, on the login, its `web-fetch` agent are also listed at start-up. None adds a tool beyond the fixed list, and every Skill call in the rehearsal, the pilot and the 108 measured runs loaded the pinned review skill.

## Current state

- Built 2026-12-21: case builder, runner, guard, trace reader and scorer under `tools/evals/review-benchmark/`, with offline tests (`tests/test-review-benchmark-tools.sh`).
- DeepSeek rehearsal, 2026-12-21, tuning cases only, all 5 planned repeats: 114 runs (110 counted, 1 interrupted and rerun, 3 stopped by the first stop rule and kept as `old_limit`); $31.41 of $40 (runs $29.91, scoring $1.45, probes $0.05). One reviewer $0.147 and 8.1 minutes a run, three reviewers $0.369 and 10.2 minutes; the right reviewer count in 110 of 110. Shown: three reviewers 0.89, one 0.47 (+41 points, p = 0.125, not shown). No false must-fix or should-fix on healthy changes, apart from one should-fix the scorer settled as not provable. Pass rule met: no refused call ran, no unreadable trace, no crash.
- Claude pilot, 2026-12-21, Opus 5.5 on the login: 7 of 7 runs counted; $28.08 of $35 (runs $25.95, scoring $1.46, probes $0.67). One reviewer $1.68 and 3.8 minutes a run, three reviewers $3.97 and 4.6 minutes, review-fix $6.33 and 9.3 minutes. T1 and T6 were raised, kept and shown in every arm. TC2's noise: 1 false should-fix besides its known defect. The judge got 12 of 12 examples right twice. All five pass rules met. No run reached its `--max-budget-usd`, so that limit is not exercised on the login. The weekly all-models limit went from 42% to 44% across the pilot, mixed with the building session's own use.
- The plan's 1.15 rule fired after the pilot (three reviewers $3.97 against $3.00). At measured costs, steps 3 and 4 come to about $181 for the runs with 2 repeats per case, $288 with 3 and $435 with 5, plus about $0.20 a run for scoring; by the pilot's share, 3 repeats would use roughly a fifth of the weekly limit.
- Step 3, 2026-12-22, Opus 5.5 on the login: 13 of 13 runs counted; $27.24 with scoring (runs $25.89). One reviewer $1.99 a run. Its shown score over the whole set is 0.56 (group average, one repeat), under the 75% stop. The judge got 12 of 12 examples right twice. The 1.15 rule fired (D-RB-9).
- Steps 3 and 4 together, 2026-12-22 to 2026-12-23, Opus 5.5 and Claude Code 2.1.323 in every run: 108 runs, 101 counted, 7 void (each a URL in a refused command). One case was void twice, so it is left out of repeat 3 in both arms. $362.69 of $410 (runs $342.61, scoring $20.08). The two judges split on no answer that counts. The weekly all-models limit went from 45% to 67%, mixed with other use. The scores below are the share of the 13 known defects, averaged by group (0.70 = 70%).

  | | One reviewer | Three reviewers |
  |---|---|---|
  | Defects raised | 0.70 | 0.85 |
  | Defects kept by the confirmation step | 0.70 | 0.81 |
  | **Defects shown in the report** | **0.70** | **0.81** |
  | Shown, tuning cases / held-out cases | 0.73 / 0.67 | 0.79 / 0.83 |
  | False must-fix or should-fix, 12 runs on healthy changes | 0 | 0 |
  | Other real problems found in those runs, any severity (total) | 26 | 70 |
  | Cost and time a run | $1.98, 5.3 minutes | $4.28, 5.6 minutes |

  Without the two soft keys, shown is 0.75 with one reviewer and 0.83 with three. **Three against one: +11.5 points, p = 0.188, not shown** (the claim needs 15 points and p ≤ 0.05). A first estimate for two of the three reviewers is 0.77 at the raised stage. For 5 of 13 defects, some run had only one of its three reviewers raise the defect, so fewer reviewers could lose finds. This is not evidence that the set is large enough.
- Baseline for later versions (R-RB-23): the 50 counted three-reviewer runs. They stay in the local answers folder.
- Not run: the two-reviewer arm.
