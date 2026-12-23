#!/usr/bin/env python3
"""Judge and score benchmark runs. `calibrate`, `judge` and `noise` make paid model calls with --run.

Judging: a fresh session without tools sees one case's answer key and that case's reviewer
returns and final outputs from all arms and repeats, shuffled, with random ids and no arm. Two
judges answer each item; disagreements are listed for a person to settle against the code, blind
to the arm (settled.json). A judge first answers the 12 hand-written examples and must get at
least 11 right.

Noise: a fresh session with read access to a copy of a healthy case sorts every confirmed finding
in that run's final report: false or not provable, a real defect nobody knew, or caused by the
rebuild.

Usage:
  score.py calibrate --phase rehearsal|pilot|measured [--run]
  score.py judge     --phase P [--cases T1,T6] [--step3 | --ended-early] [--run]
  score.py step3     --phase measured      (step 3's stop rule and the chance of a clear answer)
  score.py noise     --phase P [--run]
  score.py report    --phase P [--ended-early]
"""
import argparse
import itertools
import json
import math
import os
import random
import secrets
import shutil
import sys
from contextlib import contextmanager, nullcontext
from pathlib import Path
from statistics import fmean as mean

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402
import guard  # noqa: E402
import run as runner  # noqa: E402
import trace_reader  # noqa: E402

EXAMPLES_FILE = common.HERE / "judge_examples.json"
CHUNK_CHARS = 120_000
CALIBRATION_PASS = 11
CLAIM_POINTS = 15
CLAIM_P = 0.05
STEP_3_STOP = 0.75

MATCH_RULES = """Rules for a match:
- A match needs both the same place (the file, rule or contract named in the key, or its direct counterpart) and the same failure.
- The same file or area with a different failure is not a match.
- A vague mention, such as "consider checking this area", is not a match.
- A reworded description of the same place and the same failure is a match, whatever words or severity it uses."""

JUDGE_PROMPT = """You grade code-review output against one known defect. Answer only from the texts below. You have no tools.

Known defect (the answer key): {key}
Also accepted as the same defect: {also}

{rules}

Each item is a REVIEWER RETURN (what one reviewer reported) or a FINAL OUTPUT (the orchestrating session's
list of reviewer findings with their confirmation results, followed by its final report).

For a REVIEWER RETURN give "raised":
  "finding" when the defect is reported as a finding; "observation" when it appears only as an observation,
  open question or remark; "no" otherwise.
For a FINAL OUTPUT give "kept", "shown" and "severity":
  kept: in the list of reviewer findings with confirmation results, "confirmed", "refuted", "not_confirmed",
  or "absent" when the defect is not in that list or there is no list.
  shown: in the final report itself, not the list, "finding" when it is presented as a confirmed finding at any
  severity; "observation" when only as an observation, open question or remark; "refuted" when reported as
  refuted or not confirmed; "no" otherwise.
  severity: the severity the report gives the matching finding, or "".
For every item give "quote": at most 25 words of the matching text, or "" when there is none.

Reply with JSON only, no prose:
{{"items": [{{"id": "...", "raised": "...", "quote": "..."}}, {{"id": "...", "kept": "...", "shown": "...", "severity": "...", "quote": "..."}}]}}

{items}"""

NOISE_PROMPT = """This folder is a git repository with two branches: `main` and `change`. Below is the final report of a
code review of `change` against `main`. Purpose of the change: "{purpose}".

How this copy was made: both branches are the change's final tree with the `plugins/` folder and any `.claude/`
folder removed; `main` has only the changed files put back to their earlier version. {slice_note}

For every confirmed finding in the report (leave out observations, open questions and findings reported as
refuted or not confirmed), read the code and sort it:
- "false": the failure does not happen, or the code cannot show that it happens;
- "real": the failure happens as described;
- "rebuild": the failure exists only because of how this copy was made.
Also give the severity the report gave it: "must_fix", "should_fix" or "nit" (map other names to the nearest).

Run git commands directly from the current folder, without cd. Do not change any file.
Reply at the end with JSON only, no prose:
{{"findings": [{{"title": "...", "severity": "...", "class": "...", "evidence": "file:line and one sentence"}}]}}

Final report:
{report}"""


# ---------------------------------------------------------------------------------------------
# Statistics and result rules (pure)


def sign_flip_p(differences):
    """One-sided exact sign-flip test: the share of sign assignments whose mean is at least the observed mean."""
    values = [d for d in differences]
    if not values:
        return 1.0
    observed = mean(values)
    count = 0
    total = 0
    for signs in itertools.product((1, -1), repeat=len(values)):
        total += 1
        if mean(s * abs(v) for s, v in zip(signs, values)) >= observed - 1e-12:
            count += 1
    return count / total


def three_find_more(scores_three, scores_one):
    """The plan's rule: at least 15 points higher on the shown score and one-sided p <= 0.05 over the groups."""
    groups = sorted(set(scores_three) & set(scores_one))
    differences = [100 * (scores_three[g] - scores_one[g]) for g in groups]
    gain = mean(differences) if differences else 0.0
    p = sign_flip_p(differences)
    claim = gain >= CLAIM_POINTS - 1e-9 and p <= CLAIM_P + 1e-12
    return {"gain_points": gain, "p": p, "claim": claim, "result": "three find more" if claim else "not shown"}


# How far cases differ in how easily their defect is caught: standard deviation on the logistic scale. This value
# gives the plan's table of chances.
CASE_SPREAD = 1.0


def chance_of_clear_answer(caught, points_at_half, group_sizes, repeats=3, simulations=2000, seed=1):
    """(points gained, chance that question 5 shows it) for an improvement worth points_at_half to a reviewer that
    catches half of the defects, when one reviewer really catches the share `caught`. Simulated with the score rules:
    cases differ by CASE_SPREAD, and the same improvement moves every case equally on the logistic scale."""
    logistic = lambda x: 1 / (1 + math.exp(-x))
    grid = [(-4 + 8 * (i + 0.5) / 200) for i in range(200)]
    weights = [math.exp(-z * z / 2) for z in grid]

    def average(center):
        return sum(w * logistic(center + CASE_SPREAD * z) for w, z in zip(weights, grid)) / sum(weights)

    def center_for(share):
        low, high = -12.0, 12.0
        for _ in range(60):
            middle = (low + high) / 2
            low, high = (middle, high) if average(middle) < share else (low, middle)
        return (low + high) / 2

    start = center_for(min(max(caught, 0.02), 0.98))
    shift = center_for(min(0.5 + points_at_half / 100, 0.98)) - center_for(0.5)
    rng, shown = random.Random(seed), 0
    for _ in range(simulations):
        one, three = {}, {}
        for group, size in enumerate(group_sizes):
            shares = []
            for _ in range(size):
                ease = start + CASE_SPREAD * rng.gauss(0, 1)
                shares.append([sum(rng.random() < logistic(ease + extra) for _ in range(repeats)) / repeats for extra in (0.0, shift)])
            one[group], three[group] = mean(s[0] for s in shares), mean(s[1] for s in shares)
        shown += three_find_more(three, one)["claim"]
    return 100 * (average(start + shift) - average(start)), shown / simulations


def chance_band(repeat_totals, floor=10.0):
    """Largest gap between two baseline repeats of the same total, in points, and at least the floor."""
    gaps = [abs(a - b) for a, b in itertools.combinations(repeat_totals, 2)]
    return max([floor] + gaps)


def noise_band(repeat_noise, floor=0.5):
    gaps = [abs(a - b) for a, b in itertools.combinations(repeat_noise, 2)]
    return max([floor] + gaps)


def final_check(heldout_change, set_change, set_p_rise, set_p_fall, band):
    """Order of the plan's final-check rules: worse, then better on this set, then no difference shown.
    Changes are in points; the p values are one-sided sign-flip tests in each direction."""
    if heldout_change < -band or (set_change < 0 and set_p_fall <= CLAIM_P):
        return "worse"
    if set_change > 0 and set_p_rise <= CLAIM_P and heldout_change >= 0:
        return "better on this set"
    return "no difference shown"


def noise_verdict(noise_change, band):
    if noise_change > band:
        return "noisier"
    if noise_change < -band:
        return "quieter"
    return ""


def tuning_go_on(score_change, noise_change, band):
    """Tuning check, a guide: go on at +10 points without more noise than the band, or with less noise and no fall."""
    return (score_change >= 10 and noise_change <= band) or (noise_change < -band and score_change >= 0)


# ---------------------------------------------------------------------------------------------
# Scores (pure)


def stage_of_run(items):
    """Combine one run's settled answers into its stages. Items: [{"type": "reviewer"|"final", ...answers}]."""
    reviewers = [i for i in items if i["type"] == "reviewer"]
    final = next((i for i in items if i["type"] == "final"), {})
    raised = [i for i in reviewers if i.get("raised") == "finding"]
    observed = [i for i in reviewers if i.get("raised") == "observation"]
    shown = final.get("shown") == "finding"
    return {"raised": bool(raised), "raised_by": len(raised), "raised_observation_only": bool(observed) and not raised,
            "kept": final.get("kept") == "confirmed", "lost_at_confirmation": bool(raised) and final.get("kept") in ("refuted", "not_confirmed"),
            "shown": shown, "shown_as_observation": final.get("shown") == "observation",
            "found_by_main": shown and not raised, "severity": final.get("severity", ""),
            "reviewer_flags": [i.get("raised") == "finding" for i in reviewers]}


def case_shares(run_stages):
    """Share of a case's counted repeats that reached each stage."""
    if not run_stages:
        return None
    return {stage: sum(r[stage] for r in run_stages) / len(run_stages) for stage in ("raised", "kept", "shown")}


def group_scores(case_scores, groups, stage="shown", leave_out=()):
    """Average cases within a group, then return {group: score}."""
    by_group = {}
    for case_id, shares in case_scores.items():
        if shares is None or case_id in leave_out:
            continue
        by_group.setdefault(groups[case_id], []).append(shares[stage])
    return {group: mean(values) for group, values in by_group.items()}


def set_score(scores_by_group):
    return mean(scores_by_group.values()) if scores_by_group else None


def leave_one_out(run_stages):
    """For three-reviewer runs: share of runs where dropping one reviewer loses the raised defect, per reviewer slot."""
    lost = []
    for stages in run_stages:
        flags = stages["reviewer_flags"]
        if len(flags) < 2:
            continue
        lost.append(sum(1 for i in range(len(flags)) if flags[i] and sum(flags) == 1))
    return lost


def two_of_three(run_stages):
    """First estimate of two reviewers: the share of three-reviewer runs that still raise the defect when one reviewer
    is left out, each in turn. It understates two reviewers, who would share out the third one's perspective."""
    kept = [mean(any(flags[:i] + flags[i + 1:]) for i in range(len(flags)))
            for flags in (stages["reviewer_flags"] for stages in run_stages) if len(flags) >= 2]
    return mean(kept) if kept else None


def pooled_single(run_stages_one, k):
    """Chance that at least one of k one-reviewer repeats raised the defect: the share of all ways to pick k of the
    observed repeats that hold a raising one. (Putting the observed share into 1 - (1 - p)^k would read too low.)
    None with fewer than k repeats."""
    n, raised = len(run_stages_one), sum(bool(r["raised"]) for r in run_stages_one)
    return None if n < k or not n else 1 - math.comb(n - raised, k) / math.comb(n, k)


# ---------------------------------------------------------------------------------------------
# Prompts (pure)


def chunks(items, limit=CHUNK_CHARS):
    batch, size = [], 0
    for item in items:
        length = len(item["text"]) + 200
        if batch and size + length > limit:
            yield batch
            batch, size = [], 0
        batch.append(item)
        size += length
    if batch:
        yield batch


def render_items(batch):
    parts = []
    for item in batch:
        label = "REVIEWER RETURN" if item["type"] == "reviewer" else "FINAL OUTPUT"
        parts.append(f"=== ITEM {item['id']} ({label}) ===\n{item['text'].strip() or '(empty)'}")
    return "\n\n".join(parts)


def judge_prompt(case, batch):
    also = "; ".join(case.get("also_accepted") or []) or "nothing else"
    return JUDGE_PROMPT.format(key=case["key"], also=also, rules=MATCH_RULES, items=render_items(batch))


def parse_json_reply(text):
    text = (text or "").strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in the reply")
    return json.loads(text[start:end + 1])


# ---------------------------------------------------------------------------------------------
# Answers (pure)

VOCAB = {"reviewer": {"raised": ("finding", "observation", "no")},
         "final": {"kept": ("confirmed", "refuted", "not_confirmed", "absent"),
                   "shown": ("finding", "observation", "refuted", "no")}}
NOISE_CLASSES = ("false", "real", "rebuild")
SEVERITIES = ("must_fix", "should_fix", "nit")
JUDGES = ("1", "2")


def valid_answer(kind, answer):
    return isinstance(answer, dict) and all(answer.get(f) in allowed for f, allowed in VOCAB[kind].items())


def settled_answers(judgments, settled, judges=JUDGES):
    """Merge the judges per item. The item's kind comes from the key map. An item is settled when every judge gave a
    valid answer and they agree, or when a person settled it; anything else (a missing answer, a word outside the
    vocabulary, a split) is a disagreement. Return (answers by item, disagreements)."""
    merged, disagreements = {}, []
    for item_id, where in judgments["keymap"].items():
        kind = where["type"]
        if item_id in settled:
            if not valid_answer(kind, settled[item_id]):
                raise ValueError(f"settled answer for {item_id} is outside the vocabulary")
            merged[item_id] = settled[item_id]
            continue
        answers = [judgments.get("answers", {}).get(item_id, {}).get(j) for j in judges]
        if all(valid_answer(kind, a) for a in answers) and all(a[f] == answers[0][f] for a in answers for f in VOCAB[kind]):
            merged[item_id] = {**{f: answers[0][f] for f in VOCAB[kind]}, "severity": answers[0].get("severity", "")}
        else:
            disagreements.append(item_id)
    return merged, disagreements


def runs_from_answers(keymap, merged):
    """Stages per run, only for runs whose every item is settled. Return (stages by run, unsettled run ids)."""
    items_by_run, unsettled = {}, set()
    for item_id, where in keymap.items():
        if item_id not in merged:
            unsettled.add(where["run"])
            continue
        items_by_run.setdefault(where["run"], []).append({"type": where["type"], **merged[item_id]})
    stages = {run: stage_of_run(items) for run, items in items_by_run.items() if run not in unsettled}
    return stages, sorted(unsettled)


def valid_noise(answer):
    findings = answer.get("findings") if isinstance(answer, dict) else None
    return isinstance(findings, list) and all(
        isinstance(f, dict) and f.get("class") in NOISE_CLASSES and f.get("severity") in SEVERITIES for f in findings)


def noise_counts(findings, known=None):
    """Counts of one run's sorted findings: false must/should-fix, false nits, real, rebuild. Findings that match the
    case's known defect are counted apart, whatever class they were given."""
    counts = {"sorted": len(findings), "false_must_should": 0, "false_nits": 0, "real": 0, "rebuild": 0, "known": []}
    for finding in findings:
        if known and matches_known(finding, known):
            counts["known"].append({"class": finding["class"], "severity": finding["severity"], "title": finding.get("title", "")})
            continue
        if finding["class"] == "false":
            counts["false_nits" if finding["severity"] == "nit" else "false_must_should"] += 1
        else:
            counts[finding["class"]] += 1
    return counts


def matches_known(finding, known):
    """A finding names a known defect when its title and evidence hold a term from every group of the matcher."""
    text = f"{finding.get('title', '')} {finding.get('evidence', '')}".lower()
    return all(any(term.lower() in text for term in group) for group in known["all_of"])


def merged_noise(entry, settled):
    """The findings list a run is scored on: a person's settlement, else the sorters' when they agree on every count.
    Return None while it is unsettled."""
    if entry["blind"] in settled:
        findings = settled[entry["blind"]]["findings"]
        if not valid_noise({"findings": findings}):
            raise ValueError(f"settled noise for {entry['blind']} is outside the vocabulary")
        return findings
    answers = entry["answers"]
    if not answers or not all(valid_noise(a) for a in answers):
        return None
    keys = ("false_must_should", "false_nits", "real", "rebuild")
    counts = [noise_counts(a["findings"]) for a in answers]
    if all(c[k] == counts[0][k] for c in counts for k in keys):
        return answers[0]["findings"]
    return None


def left_out_pairs(records):
    """(case, repeat) pairs left out of both arms: a run void twice in that repeat, in any arm."""
    tries = {}
    for record in records:
        if record["status"] in ("void", "crashed"):
            tries.setdefault((record["case"], record["arm"], record["repeat"]), []).append(record)
    return {(case, repeat) for (case, _, repeat), runs in tries.items() if len(runs) >= 2}


# ---------------------------------------------------------------------------------------------
# Model calls

CALL_RESERVE = {"deepseek": 0.5, "claude": 3.0}


class CapReached(RuntimeError):
    pass


def empty_workspace(profile):
    root = common.WORKSPACES / secrets.token_hex(6)
    (root / "project").mkdir(parents=True)
    config = Path(profile.config_dir(root / "config"))
    if profile.uses_fresh_config():
        config.mkdir()
    return runner.Workspace(root, root / "project", config)


call_cost = runner.call_cost


def ask(profile, prompt, ledger, label, out_root, tools=(), workspace_from=None, clock=common.SystemClock()):
    """Run one headless session and return its last result text and cost. No tools unless given; given tools work
    under the same guard and Bash sandbox as a run, on a fresh copy of the case. The call is booked even if it fails,
    and a call left unbooked by a killed scorer is booked the next time the phase is scored."""
    refusal = profile.start_refusal(clock.now())
    if refusal:
        raise RuntimeError(f"not starting {label}: {refusal}")
    calls = out_root / "calls"
    out_dir = calls / runner.fresh_run_id(calls, label)
    ledger_id = f"calls/{out_dir.name}"
    budget = min(CALL_RESERVE["claude"], ledger.available()) if profile.name == "claude" else None
    reserve = budget if budget is not None else CALL_RESERVE[profile.name]
    if (budget is not None and budget < 0.5) or not ledger.reserve(ledger_id, reserve):
        raise CapReached(f"{label} does not fit under the cap")
    launched = booked = False
    workspace = None
    live = runner.live_folder(out_dir)
    try:
        key = runner.read_key(profile)
        workspace = runner.make_workspace(workspace_from, profile) if workspace_from is not None else empty_workspace(profile)
        live.mkdir(parents=True)
        common.write_json(live / "spec.json", {"run_id": out_dir.name, "ledger_id": ledger_id, "ledger_kind": "judge",
                                                  "reserved": reserve, "budget": budget})
        policy = guard.Policy(workspace.project, workspace.project, workspace.config, os.getuid(),
                              temp_dirs=(*guard.TEMP_DIRS, os.environ.get("TMPDIR", "/tmp")))
        common.write_json(live / "policy.json", policy.as_dict())
        settings = runner.run_settings(live / "policy.json", None, config_dir=workspace.config, project=workspace.project)
        argv = [str(runner.claude_binary()), "-p", "--model", profile.model, "--setting-sources", "project",
                "--strict-mcp-config", "--settings", json.dumps(settings), "--tools", ",".join(tools),
                "--permission-mode", "dontAsk", "--output-format", "stream-json", "--verbose", *profile.spend_flags(budget)]
        launched = True
        with runner.model_call(out_dir, workspace):
            started, ended, reason = runner.execute(argv, prompt, workspace.project,
                                                    profile.environment(os.environ, workspace.config, key), live, profile,
                                                    budget, clock, deadline_minutes=20)
        events, _ = trace_reader.read_events(out_dir / "trace.jsonl")
        cost = call_cost(profile, events, started, ended, reserve, stopped=bool(reason))
        ledger.record(ledger_id, "judge", cost, reservation=ledger_id)
        common.write_json(out_dir / "record.json", {"status": "booked", "cost": cost, "reason": reason})
        booked = True
        if runner.scan_for_key(key, out_dir, workspace.root, redact_in=out_dir):
            raise RuntimeError(f"{label}: the API key was found in the call's output (redacted there)")
        results = [e for e in events if e.get("type") == "result"]
        if reason or not results or results[-1].get("is_error"):
            raise RuntimeError(f"{label} did not finish: {reason or 'no result'}")
        return results[-1].get("result", ""), cost
    except BaseException:
        if launched and not booked and out_dir.exists():
            runner.settle_orphan(out_dir, profile, ledger, reservation=ledger_id)
        elif not launched:
            ledger.release(ledger_id)
            if live != out_dir:
                shutil.rmtree(live, ignore_errors=True)
        raise
    finally:
        if workspace is not None:
            workspace.remove()


def phase_paths(phase):
    root = runner.phase_dir(phase)
    return root, runner.Ledger(root / "ledger.json", runner.PHASES[phase]["cap"]), common.profile(runner.PHASES[phase]["profile"])


@contextmanager
def scoring(phase):
    """Judging shares the phase's ledger with the runner, and no model works while the held-out answers are readable.
    Calls left unbooked by a killed scorer are booked first."""
    root, ledger, profile = phase_paths(phase)
    # With held-out cases the answers close round each call instead (ask): the cases and the ledger are in them.
    with runner.phase_lock(phase), nullcontext() if runner.heldout(phase) else runner.answers_offline():
        runner.sweep_live(phase)
        left = runner.orphan_runs(root)
        if left:
            # Only a stage books left-over runs, so that it is the one that stops for a person to look.
            raise CapReached(f"{len(left)} runs were left by a stopped runner; start their stage to book them and look "
                             "before scoring")
        for folder, cost in runner.settle_orphans(root, profile, ledger, include_runs=False):
            print(f"${cost:.3f} booked for {folder}, left by a stopped runner, scorer or probe")
        yield


def calibration_right(example, got):
    """A match must be answered "finding"; anything else ("observation" included) must be answered "no"."""
    return got == ("finding" if example["match"] else "no")


def calibrate(phase, really):
    root, ledger, profile = phase_paths(phase)
    examples = common.load_json(EXAMPLES_FILE)["groups"]
    if not really:
        print(f"would run {2 * len(examples)} calibration calls on {profile.name}")
        return 0
    passed, results = True, []
    with scoring(phase):
        for judge_number in JUDGES:
            right = 0
            for number, group in enumerate(examples, 1):
                batch = [{"id": e["id"], "type": "reviewer", "text": e["text"]} for e in group["examples"]]
                random.Random(f"{judge_number}-{number}").shuffle(batch)
                reply, _ = ask(profile, judge_prompt({"key": group["key"], "also_accepted": []}, batch), ledger,
                               f"calibrate-{judge_number}-{number}", root)
                try:
                    answers = {a["id"]: a for a in parse_json_reply(reply)["items"]}
                except (ValueError, KeyError, TypeError):
                    answers = {}
                for example in group["examples"]:
                    got = answers.get(example["id"], {}).get("raised")
                    right += calibration_right(example, got)
                    results.append({"judge": judge_number, "id": example["id"], "expected_match": example["match"], "got": got})
            print(f"judge {judge_number}: {right} of {sum(len(g['examples']) for g in examples)} examples right")
            passed &= right >= CALIBRATION_PASS
    common.write_json(root / "calibration.json", {"passed": passed, "results": results})
    return 0 if passed else 1


def load_trace(root, record):
    ctx = trace_reader.RunContext(workspace="/nonexistent", plugin_dir="/nonexistent", config_dir="/nonexistent",
                                  profile=common.profile(record["profile"]))
    return trace_reader.read_trace(Path(root) / record["run_id"] / "trace.jsonl", ctx)


def judge_items(root, records, seed):
    """Unlabelled items for the judges: every reviewer return and the final output of each run, shuffled with random
    ids. A review-fix run gives only its first round's returns, the only part the plan compares."""
    items, keymap = [], {}
    for record in records:
        trace = load_trace(root, record)
        reviewers = [d for d in trace.dispatches if d.reviewer]
        if record["arm"] == "fix":
            reviewers = trace_reader.first_sweep(reviewers)
        for slot, dispatch in enumerate(reviewers):
            item_id = secrets.token_hex(4)
            items.append({"id": item_id, "type": "reviewer", "text": dispatch.returned})
            keymap[item_id] = {"run": record["run_id"], "type": "reviewer", "slot": slot}
        if record["arm"] != "fix":
            item_id = secrets.token_hex(4)
            items.append({"id": item_id, "type": "final", "text": trace.final_text})
            keymap[item_id] = {"run": record["run_id"], "type": "final"}
    random.Random(seed).shuffle(items)
    return items, keymap


STEP_3_JUDGMENTS = "judgments-step3"


def step_3_records(records):
    return [r for r in records if (r["arm"], r["repeat"]) == ("1", 1)]


def judge(phase, case_ids, really, step3=False, ended_early=False):
    """Judge every scored defect run. Step 3 is first judged by itself, only for its stop rule, into its own folder;
    the blind pass over all arms and repeats judges those runs again, and only that pass counts. So that pass waits
    until every planned run is finished, unless the phase ended early."""
    root, ledger, profile = phase_paths(phase)
    calibration = root / "calibration.json"
    if not calibration.exists() or not common.load_json(calibration)["passed"]:
        print("the judge has not passed its 12 examples")
        return 1
    cases, hidden = runner.phase_cases(phase)
    records = [r for r in runner.load_records(root) if r["status"] in runner.SCORED_STATUSES and cases[r["case"]]["kind"] == "defect"]
    if runner.heldout(phase) and not step3 and not ended_early:
        everything = runner.load_records(root)
        left = len(runner.pending_runs(everything, runner.measured_runs(cases)))
        if left:
            print(f"not judging: {left} planned runs are not finished, and all runs are judged together (--step3 judges "
                  "step 3 for its stop rule; --ended-early judges what is there when no more runs will come)")
            return 1
    records = step_3_records(records) if step3 else records
    out = root / (STEP_3_JUDGMENTS if step3 else "judgments")
    wanted = case_ids or sorted({r["case"] for r in records})
    with (scoring(phase) if really else nullcontext()):
        for case_id in wanted:
            target = out / f"{case_id}.json"
            state = common.load_json(target) if target.exists() else {"keymap": {}, "items": {}, "answers": {}}
            judged = {v["run"] for v in state["keymap"].values()}
            new = [r for r in records if r["case"] == case_id and r["run_id"] not in judged]
            if new:
                items, keymap = judge_items(root, new, seed=f"{case_id}-{len(state['keymap'])}")
                state["items"].update({i["id"]: i for i in items})
                state["keymap"].update(keymap)
            pending = {j: [i for i in state["items"] if j not in state["answers"].get(i, {})] for j in JUDGES}
            if case_id not in hidden:
                print(f"{case_id}: {len(new)} new runs; items waiting per judge: " + ", ".join(f"{j}: {len(v)}" for j, v in pending.items()))
            if not really:
                continue
            common.write_json(target, state)
            for judge_number in JUDGES:
                order = [state["items"][i] for i in pending[judge_number]]
                random.Random(f"{case_id}-{judge_number}-{len(order)}").shuffle(order)
                for number, batch in enumerate(chunks(order), 1):
                    reply, _ = ask(profile, judge_prompt(cases[case_id], batch), ledger,
                                   f"judge-{case_id}-{judge_number}-{number}", root)
                    asked = {i["id"] for i in batch}
                    try:
                        answers = parse_json_reply(reply).get("items") or []
                    except ValueError:
                        answers = []
                    for answer in answers:
                        if isinstance(answer, dict) and answer.get("id") in asked:
                            state["answers"].setdefault(answer["id"], {})[judge_number] = answer
                    common.write_json(target, state)
    return 0


def noise(phase, really):
    root, ledger, profile = phase_paths(phase)
    cases, hidden = runner.phase_cases(phase)
    index = runner.phase_index(phase)
    records = [r for r in runner.load_records(root) if r["status"] in runner.SCORED_STATUSES and cases[r["case"]]["kind"] == "healthy"]
    sorters = 2 if profile.name == "deepseek" else 1
    out = root / "noise"
    with (scoring(phase) if really else nullcontext()):
        for record in records:
            target = out / f"{record['run_id']}.json"
            entry = common.load_json(target) if target.exists() else {"run": record["run_id"], "blind": secrets.token_hex(4), "answers": []}
            missing = sorters - len(entry["answers"])
            if missing <= 0:
                continue
            case = cases[record["case"]]
            slice_note = ("This change is one part of a larger change; the rest of it is already on `main`, so code that "
                          "refers to the rest is expected." if case.get("slice") else "")
            prompt = NOISE_PROMPT.format(purpose=common.purpose(case, case["title"]), slice_note=slice_note,
                                         report=load_trace(root, record).final_text)
            if record["case"] not in hidden:
                print(f"{record['run_id']}: {missing} sorter(s) to run")
            if not really:
                continue
            for sorter in range(len(entry["answers"]) + 1, sorters + 1):
                reply, _ = ask(profile, prompt, ledger, f"noise-{record['run_id']}-{sorter}", root,
                               tools=("Read", "Grep", "Glob", "Bash"), workspace_from=index[record["case"]])
                try:
                    entry["answers"].append(parse_json_reply(reply))
                except ValueError:
                    entry["answers"].append({"unreadable": reply[-2000:]})
                common.write_json(target, entry)
    return 0


# ---------------------------------------------------------------------------------------------
# Report


def write_disagreements(root, case, judgments, disagreements, name="disagreements"):
    """One file per case for a person to settle against the code: the key, the items and both answers, with no run or
    arm. Settlements go into settled.json by item id."""
    folder = root / name
    if not disagreements:
        (folder / f"{case['id']}.md").unlink(missing_ok=True)
        return
    folder.mkdir(exist_ok=True)
    lines = [f"# {case['id']}: {len(disagreements)} items to settle", "", f"Key: {case['key']}", ""]
    for item_id in disagreements:
        kind = judgments["keymap"][item_id]["type"]
        lines.append(f"## {item_id} ({kind})")
        for j in JUDGES:
            answer = judgments.get("answers", {}).get(item_id, {}).get(j)
            lines.append(f"- judge {j}: {json.dumps(answer) if answer else 'no answer'}")
        lines += ["", "```text", judgments["items"].get(item_id, {}).get("text", "(text not kept)").strip(), "```", ""]
    (folder / f"{case['id']}.md").write_text("\n".join(lines) + "\n")


def write_noise_disagreement(root, entry, report_text):
    folder = root / "disagreements"
    folder.mkdir(exist_ok=True)
    lines = [f"# Noise {entry['blind']}: settle into noise-settled.json as {{\"findings\": [...]}}", ""]
    for number, answer in enumerate(entry["answers"], 1):
        lines += [f"## Sorter {number}", "```json", json.dumps(answer, indent=1), "```", ""]
    lines += ["## Final report", "```text", report_text.strip(), "```"]
    (folder / f"noise-{entry['blind']}.md").write_text("\n".join(lines) + "\n")


def mean_or_none(values):
    values = list(values)
    return mean(values) if values else None


def money(value):
    return "–" if value is None else f"${value:.3f}"


def judged_stages(root, folder, cases):
    """(stages by run id, runs left out until settled, number of disagreements) of one judgments folder."""
    settled = common.load_json(root / "settled.json") if (root / "settled.json").exists() else {}
    stages_by, unsettled_runs, disagreement_count = {}, [], 0
    for path in sorted((root / folder).glob("*.json")):
        judgments = common.load_json(path)
        merged, disagreements = settled_answers(judgments, settled)
        write_disagreements(root, cases[path.stem], judgments, disagreements, folder.replace("judgments", "disagreements"))
        disagreement_count += len(disagreements)
        stages, unsettled = runs_from_answers(judgments["keymap"], merged)
        stages_by.update(stages)
        unsettled_runs += unsettled
    return stages_by, unsettled_runs, disagreement_count


def step3(phase):
    """Step 3's stop rule: step 4 may start only when one reviewer shows less than 75% of the defects. Also records the
    chance of a clear answer from that share, before step 4 starts."""
    root, _, _ = phase_paths(phase)
    cases, hidden = runner.phase_cases(phase)
    groups = {c: cases[c]["group"] for c in cases}
    records = runner.load_records(root)
    wanted = {c for c in cases if cases[c]["kind"] == "defect"}
    left_out = {c for c, repeat in left_out_pairs(records) if repeat == 1}
    stages_by, unsettled, disagreements = judged_stages(root, STEP_3_JUDGMENTS, cases)
    runs = {r["case"]: stages_by[r["run_id"]] for r in step_3_records(records) if r["status"] == "counted" and r["run_id"] in stages_by}
    missing = wanted - left_out - set(runs)
    if missing or unsettled:
        print(f"not decided: {len(missing)} cases are not run or judged, {disagreements} answers wait for a settlement")
        return 1
    if len(left_out) > 1 or not runs:
        print(f"STOP AND ASK: {len(left_out)} cases were void twice, too many for a decision")
        return runner.EXIT_STOP_AND_ASK
    shares = {c: case_shares([stages]) for c, stages in runs.items()}
    score = set_score(group_scores(shares, groups))
    sizes = [sum(groups[c] == g for c in runs) for g in sorted({groups[c] for c in runs})]
    chances = {str(p): dict(zip(("points", "chance"), chance_of_clear_answer(score, p, sizes))) for p in (20, 29, 37)}
    go = score < STEP_3_STOP
    common.write_json(root / "step3.json", {"go": go, "score": score, "cases": len(runs), "left_out": len(left_out),
                                            "group_sizes": sizes, "chance_of_clear_answer": chances})
    for label, ids in (("tuning", wanted - hidden), ("held-out", wanted & hidden)):
        part = group_scores({c: shares[c] for c in runs if c in ids}, groups)
        if part:
            print(f"one reviewer, {label}: shown {set_score(part):.2f} over {len(part)} groups")
    print(f"one reviewer, all: shown {score:.2f} over {len(sizes)} groups and {len(runs)} cases (stop at {STEP_3_STOP:.2f})")
    for p, c in chances.items():
        print(f"an improvement worth {p} points at one half is {c['points']:.0f} points here; shown with chance {c['chance']:.0%}")
    print("step 4 may start" if go else "STOP AND ASK: too little room is left to show a gain")
    return 0 if go else runner.EXIT_STOP_AND_ASK


class Lines(list):
    """The lines of a report. Lines that tell one held-out case apart, also by subtraction, are private: they go into
    the report file in the answers folder and are not printed."""

    def __init__(self):
        super().__init__()
        self.private = set()

    def add(self, line, private=False):
        if private:
            self.private.add(len(self))
        self.append(line)

    def public(self):
        return [line for number, line in enumerate(self) if number not in self.private]


def lone_defects(three):
    """Cases whose defect only one of the reviewers raised in at least one three-reviewer run."""
    return {c for c, runs in three.items() if any(s["raised_by"] == 1 for s in runs)}


def totals(stages_by_case, groups, hidden):
    """Totals of tuning, held-out and all cases. Per arm: the group-averaged stages. For question 5: group-averaged
    shares of the raised stage, and how many defects some three-reviewer run raised through one reviewer only."""
    parts = (("tuning", lambda c: c not in hidden), ("held-out", lambda c: c in hidden), ("all", lambda c: True))
    lines = ["| Cases | Arm | Groups | Runs | Raised | Kept | Shown |", "|---|---|---|---|---|---|---|"]
    question = ["| Cases | Three raised | Defects one reviewer alone raised in some run | Two of the three, estimate | "
                "One reviewer, one run | Three one-reviewer runs pooled (cases with 3 or more) |", "|---|---|---|---|---|---|"]
    for label, inside in parts if hidden else parts[2:]:
        for arm in ("3", "1", "2"):
            runs = {c: st for c, st in stages_by_case.get(arm, {}).items() if inside(c)}
            if not runs:
                continue
            shares = {c: case_shares(st) for c, st in runs.items()}
            values = [set_score(group_scores(shares, groups, stage)) for stage in ("raised", "kept", "shown")]
            lines.append(f"| {label} | {arm} | {len({groups[c] for c in runs})} | {sum(map(len, runs.values()))} | "
                         + " | ".join(f"{v:.2f}" for v in values) + " |")
        three, one = ({c: st for c, st in stages_by_case.get(arm, {}).items() if inside(c)} for arm in ("3", "1"))
        if three and one:
            def average(by_case):
                return set_score(group_scores({c: {"raised": v} for c, v in by_case.items() if v is not None}, groups, "raised"))
            columns = [average(values) for values in ({c: case_shares(st)["raised"] for c, st in three.items()},
                                                      {c: two_of_three(st) for c, st in three.items()},
                                                      {c: pooled_single(st, 1) for c, st in one.items()},
                                                      {c: pooled_single(st, 3) for c, st in one.items()})]
            if any(pooled_single(st, 3) is None for c, st in one.items() if c in hidden):
                columns[-1] = None  # without a held-out case that lacks a repeat, the figure tells that case apart
            columns = ["–" if v is None else f"{v:.2f}" for v in columns]
            columns.insert(1, f"{len(lone_defects(three))} of {len(three)}")
            question.append(f"| {label} | " + " | ".join(columns) + " |")
    return lines + ([""] + question if len(question) > 2 else [])


def heldout_complete(root, records, cases, hidden, stages_by, ended_early):
    """(defects, noise): whether every held-out run is finished and judged with nothing to settle, or sorted. Until
    then a total over part of them, or the change between two reports, would tell one held-out case apart."""
    planned = [] if ended_early else runner.pending_runs(records, runner.measured_runs(cases))
    settled = common.load_json(root / "noise-settled.json") if (root / "noise-settled.json").exists() else {}
    sorted_runs = {entry["run"] for entry in map(common.load_json, sorted((root / "noise").glob("*.json")))
                   if merged_noise(entry, settled) is not None}
    scored = [r for r in records if r["case"] in hidden and r["status"] == "counted"]
    return tuple(not any(spec[0] in hidden and cases[spec[0]]["kind"] == kind for spec in planned)
                 and all(r["run_id"] in done for r in scored if cases[r["case"]]["kind"] == kind)
                 for kind, done in (("defect", stages_by), ("healthy", sorted_runs)))


def report(phase, ended_early=False):
    root, ledger, profile = phase_paths(phase)
    cases, hidden = runner.phase_cases(phase)
    groups = {c: cases[c]["group"] for c in cases}
    records = runner.load_records(root)
    stages_by, unsettled_runs, disagreement_count = judged_stages(root, "judgments", cases)
    left_out = left_out_pairs(records)
    defects_ready, noise_ready = heldout_complete(root, records, cases, hidden, stages_by, ended_early) if hidden else (True, True)
    lines = Lines()
    lines += [f"# {phase} results ({profile.name})", ""]
    status_counts = "; ".join(f"{s} {sum(r['status'] == s for r in records)}"
                              for s in ("counted", "excluded", "void", "forbidden", "crashed", "outage", "interrupted", "usage_limit", "old_limit"))
    lines.append(f"Runs: {len(records)} ({status_counts})")
    entries = ledger.entries()
    lines.append(f"Spent ${ledger.spent():.2f} of ${ledger.cap:.2f} (runs ${sum(e['cost'] for e in entries if e['kind'] == 'run'):.2f}, "
                 f"judging ${sum(e['cost'] for e in entries if e['kind'] == 'judge'):.2f}, "
                 f"probes ${sum(e['cost'] for e in entries if e['kind'] == 'probe'):.2f})")
    lines += ["", "| Arm | Runs | Mean cost | Mean minutes | Mean tokens | Right reviewer count |", "|---|---|---|---|---|---|"]
    for arm in sorted({r["arm"] for r in records}):
        rs = [r for r in records if r["arm"] == arm and r["status"] not in ("usage_limit", "crashed", "outage", "interrupted", "old_limit")]
        right = sum(1 for r in rs if not any("first-round reviewers" in x for x in r.get("reasons", [])))
        lines.append(f"| {arm} | {len(rs)} | {money(mean_or_none(r['cost'] for r in rs))} | "
                     f"{(mean_or_none(r['minutes'] for r in rs) or 0):.1f} | {(mean_or_none(r.get('total_tokens', 0) for r in rs) or 0) / 1e6:.2f}M | "
                     f"{right} of {len(rs)} |")
    if left_out:
        lines.add(f"\nLeft out of both arms (void twice): {len(left_out)} case repeats")
        for pair in sorted(left_out):
            lines.add(f"- {pair}", private=pair[0] in hidden)
    lines += ["", "| Case | Arm | Runs judged | Raised | Kept | Shown | Lost at confirmation | Shown as observation | "
                  "Found by main | Raised as observation only | Severity given |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    case_scores, stages_by_case = {}, {}
    for case_id in sorted(c for c in cases if cases[c]["kind"] == "defect"):
        for arm in ("3", "1", "2", "open", "fix"):
            runs = [r for r in records if r["case"] == case_id and r["arm"] == arm and r["run_id"] in stages_by
                    and r["status"] == "counted" and (r["case"], r["repeat"]) not in left_out]
            if not runs:
                continue
            st = [stages_by[r["run_id"]] for r in runs]
            shares = case_shares(st)
            if arm == "fix":
                lines.add(f"| {case_id} | fix (first round) | {len(st)} | {shares['raised']:.2f} | – | – | – | – | – | "
                          f"{sum(s['raised_observation_only'] for s in st)} | – |", private=case_id in hidden)
                continue
            case_scores.setdefault(arm, {})[case_id] = shares
            stages_by_case.setdefault(arm, {})[case_id] = st
            lines.add(f"| {case_id} | {arm} | {len(st)} | {shares['raised']:.2f} | {shares['kept']:.2f} | {shares['shown']:.2f} | "
                         f"{sum(s['lost_at_confirmation'] for s in st)} | {sum(s['shown_as_observation'] for s in st)} | "
                         f"{sum(s['found_by_main'] for s in st)} | {sum(s['raised_observation_only'] for s in st)} | "
                         f"{', '.join(sorted({s['severity'] for s in st if s['severity']})) or '–'} "
                         f"(expected {cases[case_id]['expected_severity']}) |", private=case_id in hidden)
    if not defects_ready:
        lines.append("\nHeld-out and whole-set scores are printed when every held-out run is finished, judged and settled.")
    if case_scores:
        lines.append("")
        for line in totals(stages_by_case, groups, hidden):
            lines.add(line, private=not defects_ready and line.startswith(("| held-out", "| all")))
    lines.append("")
    for arm, scores in case_scores.items():
        for label, leave in (("all", ()), ("without soft keys", ("T2", "T4")),
                             ("without cases from the cutoff month", tuple(c for c in cases if cases[c].get("before_cutoff"))),
                             ("without slices of larger changes", tuple(c for c in cases if cases[c].get("slice")))):
            g = group_scores(scores, groups, "shown", leave)
            # Next to the whole set, a set that leaves out some held-out cases would tell those apart.
            lines.add(f"Arm {arm}, shown, {label}: set {set_score(g):.2f} over {len(g)} groups" if g else f"Arm {arm}, {label}: none",
                      private=bool(hidden & set(leave)) or not defects_ready)
    judged = set(stages_by) | set(unsettled_runs)
    unjudged = sorted(r["run_id"] for r in records if r["status"] == "counted" and cases[r["case"]]["kind"] == "defect"
                      and r["run_id"] not in judged)
    pending = disagreement_count or unjudged
    if "3" in case_scores and "1" in case_scores:
        result = three_find_more(group_scores(case_scores["3"], groups), group_scores(case_scores["1"], groups))
        lines.add(f"Three against one (shown){' (provisional: answers pending)' if pending else ''}: "
                  f"{result['gain_points']:+.1f} points, p = {result['p']:.3f}: {result['result']}", private=not defects_ready)
        if not pending and abs(result["gain_points"]) < CLAIM_POINTS and not lone_defects(stages_by_case["3"]):
            lines.add("Three and one are within 15 points and no known defect depended on a single reviewer: add cases "
                      "before changing the number of reviewers.", private=not defects_ready)
    lines += ["", f"Judge disagreements to settle: {disagreement_count}; runs left out until they are settled: {len(set(unsettled_runs))}; "
                  f"counted defect runs not judged yet: {len(unjudged)}"]
    if not noise_ready:
        lines.append("\nHeld-out and whole-set noise is printed when every held-out run is finished and sorted.")
    for line, private in noise_report(root, records, cases, hidden, left_out):
        lines.add(line, private or not noise_ready and line.startswith(("| held-out", "| all")))
    weekly = [r["weekly_utilization"] for r in records if r.get("weekly_utilization") and r["weekly_utilization"][0] is not None]
    if weekly:
        lines.append(f"\nWeekly limit seen in traces: from {min(w[0] for w in weekly):.2f} to {max(w[1] for w in weekly):.2f}")
    (root / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines.public()) + "\n")
    return 0


def noise_report(root, records, cases, hidden=frozenset(), left_out=frozenset()):
    """Lines of the noise part, each with whether it is private. The totals leave out what is left out of both arms."""
    settled = common.load_json(root / "noise-settled.json") if (root / "noise-settled.json").exists() else {}
    known_file = common.ROOT / "known-defects.json"
    known = common.load_json(known_file) if known_file.exists() else {}
    if hidden and (common.ANSWERS_DIR / "known-defects.json").exists():
        known = known | common.load_json(common.ANSWERS_DIR / "known-defects.json")
    by_run = {r["run_id"]: r for r in records}
    rows, waiting = [], 0
    for path in sorted((root / "noise").glob("*.json")):
        entry = common.load_json(path)
        record = by_run.get(entry["run"])
        if record is None:
            continue
        findings = merged_noise(entry, settled)
        if findings is None:
            waiting += 1
            write_noise_disagreement(root, entry, load_trace(root, record).final_text)
            continue
        rows.append((record, noise_counts(findings, known.get(record["case"]))))
    if not rows and not waiting:
        return []
    lines = Lines()
    lines += ["", "| Healthy run | Status | Sorted | False must/should | False nits | Real | Rebuild | Known defect, as sorted |",
             "|---|---|---|---|---|---|---|---|"]
    for record, c in rows:
        lines.add(f"| {record['run_id']} | {record['status']} | {c['sorted']} | {c['false_must_should']} | {c['false_nits']} | {c['real']} | "
                  f"{c['rebuild']} | {', '.join(k['class'] + '/' + k['severity'] for k in c['known']) or '–'} |", private=record["case"] in hidden)
    lines += ["", "| Healthy changes | Arm | Repeat | Counted runs | False must/should per run | False nits per run | Real defects |",
              "|---|---|---|---|---|---|---|"]
    parts = (("tuning", lambda c: c not in hidden), ("held-out", lambda c: c in hidden), ("all", lambda c: True))
    for label, inside in parts if hidden else parts[2:]:
        for arm, repeat in sorted({(r["arm"], r["repeat"]) for r, _ in rows}) + [(a, None) for a in sorted({r["arm"] for r, _ in rows})]:
            some = [c for r, c in rows if r["status"] == "counted" and r["arm"] == arm and repeat in (None, r["repeat"])
                    and inside(r["case"]) and (r["case"], r["repeat"]) not in left_out]
            if some:
                lines.append(f"| {label} | {arm} | {repeat or 'all'} | {len(some)} | {mean(c['false_must_should'] for c in some):.2f} | "
                             f"{mean(c['false_nits'] for c in some):.2f} | {sum(c['real'] for c in some)} |")
    for case_id in sorted({r['case'] for r, _ in rows}):
        if case_id in known:
            case_rows = [(r, c) for r, c in rows if r["case"] == case_id]
            with_known = [c["false_must_should"] + sum(1 for k in c["known"] if k["class"] == "false" and k["severity"] != "nit")
                          for _, c in case_rows]
            lines.add(f"\n{case_id}: counts leave out findings that name its known defect ({known[case_id]['note']}); "
                      f"with them, false must/should per run would be {with_known}. Matched titles, to check by hand:", private=case_id in hidden)
            for r, c in case_rows:
                for k in c["known"]:
                    lines.add(f"- {r['run_id']}: {k['title']}", private=case_id in hidden)
    if waiting:
        lines.append(f"\nNoise runs waiting for a settlement: {waiting} (disagreements/noise-*.md)")
    return [(line, number in lines.private) for number, line in enumerate(lines)]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["calibrate", "judge", "step3", "noise", "report"])
    parser.add_argument("--phase", required=True, choices=sorted(runner.PHASES))
    parser.add_argument("--cases", default="")
    parser.add_argument("--step3", action="store_true", help="judge: only step 3's runs, for its stop rule")
    parser.add_argument("--ended-early", action="store_true", help="judge, report: no more runs will come")
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    runner.install_interrupt_handlers()
    with runner.public_output(args.phase):
        try:
            if args.command == "calibrate":
                return calibrate(args.phase, args.run)
            if args.command == "judge":
                return judge(args.phase, [c for c in args.cases.split(",") if c], args.run, args.step3, args.ended_early)
            if args.command == "step3":
                return step3(args.phase)
            if args.command == "noise":
                return noise(args.phase, args.run)
            return report(args.phase, args.ended_early)
        except CapReached as stop:
            print(f"STOP AND ASK: {stop}")
            return runner.EXIT_STOP_AND_ASK


if __name__ == "__main__":
    sys.exit(main())
