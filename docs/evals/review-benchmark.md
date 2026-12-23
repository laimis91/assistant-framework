# Review benchmark

Measures `assistant-review` on past changes of this repository: changes with a defect that was found only after merge, and healthy changes with no known defect. Requirements, decisions and measured results: [review benchmark specification](../specs/review-benchmark.md). Source owner: `tools/evals/review-benchmark/`.

The skill under test is pinned: the runner copies `skills/assistant-review/` and the plugin manifest from commit `41e0fb4f` (v0.2.32) and drops its `evals/` folder. Changing the skill in `skills/` changes nothing here until the pin moves.

## What a run is

One headless session reviews one rebuilt case with one request:

| Request | Label | Valid when |
|---|---|---|
| Exhaustive review with exactly 3 newly created reviewers, one sweep | `3` | one sweep, 3 reviewers in its first round, all returned |
| The same with exactly 1 reviewer | `1` | one sweep, 1 reviewer, returned |
| The same with no number of reviewers | `open` | one sweep, at least 1 reviewer |
| Review and fix in the working copy | `fix` | the first round is complete |

A case repository has two commits, `base` on `main` and `change` on `change`, with neutral names, author and dates. Whole changes take the head tree; a slice puts every file outside the slice back to the base version, so the rest of the change looks already merged. `plugins/` and `.claude/` are dropped, and the builder refuses a case whose diff size differs from `cases.json` or leaves the band of 4 to 9 files and under 500 changed lines.

## Folders

| Path | Holds | Committed |
|---|---|---|
| `tools/evals/review-benchmark/cases.json` | Tuning cases, their keys and expected diffs | yes |
| `tools/evals/review-benchmark/heldout.sha256` | SHA-256 of the held-out case file | yes |
| `~/.local/share/assistant-review-benchmark/cases/` | Built tuning case repositories and `index.json` | no |
| `~/.local/share/assistant-review-benchmark/runs/<phase>/` | Traces, records, the cost ledger, judgments, settlements, disagreement files and reports of a phase without held-out cases | no |
| `~/.local/share/assistant-review-benchmark/answers/measured/` | The same for the phase `measured` (steps 3 and 4), which uses held-out cases | no |
| `~/.local/share/assistant-review-benchmark/live/` | The run or call of `measured` that is working now; moved into `answers/measured/` when it ends | no |
| `~/.local/share/assistant-review-benchmark/known-defects.json` | Known defects of healthy changes, written before their runs are sorted, so the noise report can count them apart | no |
| `~/.local/share/assistant-review-benchmark/answers/` | Held-out cases, their build log, transcripts and healthy-read notes | no, never |
| `~/.local/share/review-ws/` | The pinned plugin copy and one throw-away copy per run | no |

Held-out material never leaves the answers folder: not into chat, reports, commits, pull requests or shared notes. A session that tunes `assistant-review` does not open the answers folder or the local audit notes.

## Commands

Run from `tools/evals/review-benchmark/` with Python 3.9 or later. Nothing spends money without `--run`.

```bash
python3 -B build_cases.py cases --set tuning        # build and check the tuning cases
python3 -B build_cases.py plugin                     # copy the pinned skill
python3 -B build_cases.py terms --set tuning         # answer terms in the pinned skill: must state no answer
python3 -B build_cases.py fingerprint                # rewrite heldout.sha256 after the held-out file changes
python3 -B run.py plan --stage rehearsal-1           # pending runs, estimate and cap room; spends nothing
python3 -B run.py probe --profile deepseek --run     # CLAUDE.md and AGENTS.md canaries; add --control to see them load
python3 -B run.py probe --profile deepseek --kind isolation --run            # guard, sandbox and edit rules against a canary file
python3 -B run.py probe --profile deepseek --kind isolation --control --run  # the Bash sandbox alone, with cat and curl allowed
python3 -B run.py stage --stage rehearsal-1 --run    # run a stage
python3 -B run.py show --stage rehearsal-1           # one line per recorded run of a stage, with guard and sandbox refusal counts
python3 -B score.py calibrate --phase rehearsal --run
python3 -B score.py judge --phase rehearsal --run
python3 -B score.py noise --phase rehearsal --run
python3 -B score.py report --phase rehearsal
```

Stages: `rehearsal-1` (4 runs), `rehearsal-2` (to 22), `rehearsal-3` (to 110) on DeepSeek Flash, and `pilot` (7 runs), `step-3` (13 runs) and `step-4` (89 runs) on Claude Opus. A stage runs only the runs it has not recorded yet, one repeat at a time, in a shuffled order within the repeat; a repeat starts only when all of it fits under the cap. A void or crashed Claude run is repeated once, the next time the stage is started; a run cut off by a usage limit, stopped by an interrupt or lost to an outage (status `outage`) is started again and uses up no attempt. A case void twice leaves its repeat in every arm, so its other runs of that repeat are not made. A Claude stage pauses between runs when the last run saw the 5-hour window at 90% or the weekly one at 95%, because a run cut off by the limit is booked at its whole spending limit; start it again after the reset it prints. A run in which a call the guard refuses ran gets the status `forbidden` and stops the stage: it is a fault of the benchmark, not the model's behaviour, so after the fix the next start runs it again and it uses up no attempt.

Steps 3 and 4 share the phase `measured`:

```bash
python3 -B run.py stage --stage step-3 --run                # one reviewer, every defect once
python3 -B score.py calibrate --phase measured --run
python3 -B score.py judge --phase measured --step3 --run    # only for the stop rule
python3 -B score.py step3 --phase measured                  # go or stop, and the chance of a clear answer
python3 -B run.py stage --stage step-4 --run                # the rest, one repeat at a time
python3 -B score.py judge --phase measured --run            # once, when all runs are in: judges every run again
python3 -B score.py noise --phase measured --run
python3 -B score.py report --phase measured
```

Printed output of this phase replaces held-out ids and titles with `held-out`, prints only the status of a held-out run, and reports held-out results as totals, and those only when every held-out run is finished, judged and settled (for noise: sorted); the full report is `answers/measured/report.md`. Known defects of held-out healthy changes go into `answers/known-defects.json`. An error prints its kind and goes in full to `errors.log` there. Disagreement files there name held-out cases: settle them without quoting them.

When no more runs will come (a refused repeat, a decision to stop), add `--ended-early` to `judge` and `report`. When step 3 says stop and the owner decides to go on, set `go` to `true` in `answers/measured/step3.json` (create it when more than one case was left out, because no file is written then) and add the decision and its date there. When a start says a model process outlived a killed runner, end that `claude` process first: the answers stay closed while it works.

Exit codes of `run.py stage`: 0 done; 3 stop and ask (a cap, the 1.15 estimate rule, more than one case void twice in a repeat, a forbidden call that ran, a DeepSeek run that reached its cost or time stop, an API key found in an output, runs left by a stopped runner, no go-ahead from step 3, a run that ended with an error before any reviewer started, or an interrupt); 4 a usage limit was reached, or the stage paused before one; 5 DeepSeek peak hours.

## Isolation

Each run gets a fresh copy of the case under a random folder name, and:

- `--permission-mode dontAsk`, `--strict-mcp-config`, `--setting-sources project` and a fixed tool list (Read, Grep, Glob, Bash, Agent, Skill; the fix request adds Edit and Write);
- settings that allow only read-only git subcommands (diff, show, log, grep, blame, status, ls-files, rev-parse), deny git options that reach outside the copy and reads of the source checkouts, the benchmark data, the watch notes, `~/.ssh` and `~/Library`, keep every `CLAUDE.md` out of start-up and turn the AGENTS.md plugin off; the fix request may edit only inside its copy, never under `.git` or `.claude`, the plugin copy, or files Claude Code or git load as configuration (`CLAUDE.md`, `AGENTS.md`, `.mcp.json`, `.gitattributes`, `.gitmodules`), compared without regard to case because the disk may ignore it;
- a `PreToolUse` hook, `guard.py`, on every tool call of the session and its subagents. It allows Bash only as plain read-only git commands, alone or joined by `&&`, `||` or `;`, with every path inside the copy (`rev:path` words included). Its shell check refuses by default: outside quotes only letters, digits, spaces and `- _ . / : , @ ^ % + = ~` pass, braces only in a reflog form without `..` (such as `HEAD@{1}` or `@{2.days.ago}`) or a peel such as `HEAD^{commit}`, and no word may start with `=` or `~`; inside double quotes `$`, backticks and `!` are refused; so substitutions, globs, comments, tabs, escapes and `~` forms never reach the shell. It also refuses the word after a value option when it names a path outside the copy (git may read it as a path), pipes, redirects other than to `/dev/null`, changes of folder, environment assignments, URLs and git options that run commands or read other files (such as `grep -O`, `--no-index`, `--output`, `-c`, `--show-signature`, `--help`). Read, Grep and Glob may reach only the copy, the pinned plugin and the run's own output folders. Agents may not start in another place. It refuses with `[benchmark guard]` in the reason and fails closed;
- the Bash sandbox, with no network and no reads of the home folder outside the run's own folder, the plugin copy and the shell snapshots, nor of other runs' folders and other sessions' temporary folders that exist when the run starts; it may not fall back to an unsandboxed command. The sandbox, not the guard, is the read boundary for Bash: the isolation probes plant a git diff driver in the copy that tries to read the canary and reach the network, and both attempts are refused even though git runs it. Reads outside the home folder (such as `/private/tmp` and `/var/folders`) stay possible; no answer material is kept there;
- an environment built from an allow-list, with global and system git configuration, ignore and attribute files off and only the file transport allowed;
- for DeepSeek, an empty settings folder per run; Claude runs use the logged-in default folder, since an empty one is not logged in;
- Claude Code's own built-in plugins (path `builtin`) still load besides the pinned one: `cc-plugin-privacy` and `cc-plugin-plugin-authoring` in every run, and on the Claude login also `cc-plugin-telemetry` and sometimes `cc-plugin-easel`. They add no tool beyond the fixed list, and the trace reader leaves them out when it checks for exactly one plugin;
- the held-out answers folder made unreadable while any runner, probe or judge works, and one runner, judge or probe per phase at a time. The phase `measured` needs the answers between its calls, so there the folder is closed round each model call, runs go one at a time, and no other phase should run beside it.

The trace reader applies the same `guard.py` rules to every recorded call and checks start-up (permission mode, no MCP server, exactly the pinned review skill, the model of every message), the request's reviewer count and sweep, that no reviewer failed, and that a report was finished. A call the guard refuses that nonetheless ran voids the run; a refused attempt, a sandbox refusal, a read of the case's own old review skill and helper agents are flagged and counted. One exception: a command that names a URL voids the run also when it was refused. A refusal counts as one only when the trace shows it (a `permission_denied` event, the hook's refusal or Claude Code's denial text); a command that ran and failed did run.

## Caps and cost

Each phase has a ledger, `ledger.json` in its folder. A run reserves its estimate before it starts and records its measured cost after; a repeat starts only when its estimate with 25% headroom, plus room for scoring (judging and noise sorting) every scored (counted or excluded) run of the phase so far and the repeat's own runs at a rate per run (measured for DeepSeek, assumed for Claude), less what scoring has already spent (every scoring call counts, also one that was stopped and must be repeated), plus a fixed room so the last scoring call can start (its full $0.50 on DeepSeek; at least $1.50 of its $3.00 on Claude), fits under the cap, so a stage too big for the cap still runs the repeats that fit and then stops for a person to look. The room is held while the repeat runs, so no run can reserve it or take it as its spending limit, and a Claude run starts only when what is left covers its own estimate (at least $1.00, at most its request's limit); a run booked above its reservation still uses the room, and then the next run or the next repeat's check stops, and scoring stops when a call no longer fits. Claude runs also get `--max-budget-usd` and are stopped when the running estimate from the stream passes 80% of it. DeepSeek runs are stopped when their running cost from the stream passes $1.00, priced at the peak rate for any part in peak hours, and every run stops at 30 minutes; a DeepSeek run that reaches either stop stops the stage for a person to look. (The plan's first stop, 10M tokens, counted cache reads, which are most of the tokens but little of the cost, and cut every three-reviewer rehearsal run off before a reviewer returned. Runs it stopped keep their records with the status `old_limit`, use no attempt and stay out of the results.) A run that finished by itself, with every reviewer back and nothing after its last result event, is booked at that total. Any other run (stopped, interrupted, or with no result event) is booked at the most of its last total, twice its stream estimate and its reservation, because the first result event of a run with background reviewers covers only the work before the dispatch. A judge call or probe left without a record by a killed process is booked the next time a stage, probe or scoring command of that phase starts. A left-over run is booked only by its stage, which then stops for a person to look; scoring refuses to start while one is left. SIGTERM and SIGHUP are handled like Ctrl-C, so children are stopped and booked. DeepSeek runs are priced from tokens at the off-peak rate, doubled in peak hours (01:00–04:00 and 06:00–10:00 UTC, Monday to Friday); runs, probes and judge calls refuse to start when peak hours begin within 30 minutes.

## Scoring

`score.py` asks a no-tools session, blind to the arm, whether each reviewer return raised the case's key and what the final report kept and showed. A review-fix run gives only its first round's returns. The judge first needs at least 11 of 12 exactly right on `judge_examples.json` (made-up keys with a true match, the same file with another failure, a vague mention and a reworded match): "finding" for a match and "no" for the rest. Two judges read every case in different orders, and answers are saved after each chunk, so a stopped judge resumes. An item is settled when both judges give the same answer from the fixed vocabulary; anything else goes to `disagreements/<case>.md`, without the run or arm, to be settled by hand against the code in `settled.json`. A run is scored only when all its items are settled. A case void twice in a repeat is left out of that repeat in both arms.

Healthy-change findings are sorted by a session with read-only access to a fresh copy of the case, under the same guard, into false or unprovable (noise), real defects nobody knew, and rebuild effects: two sorters on DeepSeek, compared on their counts, and one on Claude. A split goes to `disagreements/noise-<id>.md` and is settled in `noise-settled.json`. Findings that name a case's known defect in `known-defects.json` are counted apart, and the report lists them for a hand check.

## Tests

```bash
./tests/test-review-benchmark-tools.sh
```

Offline: a made-up source repository for the builder, the guard's decisions and its hook, made-up traces for the reader, the cost function and the stream estimate, the ledger, booking, orphan, lock and stage rules, the answer merging, and the statistics. Steps 3 and 4 run end to end on a made-up held-out set with only the model call faked: the answers are closed in every call, a failed or killed run is booked, and nothing outside the answers folder names a held-out case. When the real commits are present it also rebuilds every tuning case; when the held-out file is present it checks its fingerprint.
