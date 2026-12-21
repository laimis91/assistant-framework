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
  score.py calibrate --phase rehearsal|pilot [--run]
  score.py judge     --phase P [--cases T1,T6] [--run]
  score.py noise     --phase P [--run]
  score.py report    --phase P
"""
import argparse
import itertools
import json
import os
import random
import secrets
import shutil
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402
import run as runner  # noqa: E402
import trace_reader  # noqa: E402

EXAMPLES_FILE = common.HERE / "judge_examples.json"
CHUNK_CHARS = 120_000
CALIBRATION_PASS = 11
CLAIM_POINTS = 15
CLAIM_P = 0.05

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
    return {"gain_points": gain, "p": p, "claim": gain >= CLAIM_POINTS and p <= CLAIM_P,
            "result": "three find more" if gain >= CLAIM_POINTS and p <= CLAIM_P else "not shown"}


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


def pooled_single(run_stages_one, k):
    """Chance that at least one of k one-reviewer repeats raised the defect, from the observed repeats."""
    if not run_stages_one:
        return None
    p = mean(r["raised"] for r in run_stages_one)
    return 1 - (1 - p) ** k


# ---------------------------------------------------------------------------------------------
# Judging (model calls)


def judge_items(records, cases, seed):
    """Build unlabeled items for one judge: every counted run's reviewer returns and its final output."""
    items, keymap = [], {}
    rng = random.Random(seed)
    for record in records:
        trace = load_trace(record)
        for index, dispatch in enumerate(d for d in trace.dispatches if d.reviewer):
            item_id = secrets.token_hex(4)
            items.append({"id": item_id, "type": "reviewer", "text": dispatch.returned})
            keymap[item_id] = {"run": record["run_id"], "type": "reviewer", "slot": index}
        item_id = secrets.token_hex(4)
        items.append({"id": item_id, "type": "final", "text": trace.final_text})
        keymap[item_id] = {"run": record["run_id"], "type": "final"}
    rng.shuffle(items)
    return items, keymap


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


def ask(profile, prompt, ledger, label, tools=None, workspace_from=None, clock=common.SystemClock()):
    """Run one headless session and return its last result text and cost. No tools unless given."""
    key = runner.read_key(profile)
    if workspace_from is not None:
        workspace = runner.make_workspace(workspace_from, profile)
    else:
        root = common.WORKSPACES / secrets.token_hex(6)
        (root / "project").mkdir(parents=True)
        config = root / "config"
        if profile.uses_fresh_config():
            config.mkdir()
        else:
            config = Path.home() / ".claude"
        workspace = runner.Workspace(root, root / "project", config)
    out_dir = common.RUNS_DIR / "calls" / f"{label}-{secrets.token_hex(3)}"
    try:
        refusal = profile.start_refusal(clock.now())
        if refusal:
            raise RuntimeError(f"not starting {label}: {refusal}")
        argv = [str(runner.claude_binary()), "-p", "--model", profile.model, "--setting-sources", "project",
                "--strict-mcp-config", "--settings", json.dumps(runner.run_settings()), "--tools", ",".join(tools) if tools else "",
                "--permission-mode", "dontAsk", "--output-format", "stream-json", "--verbose",
                *profile.spend_flags(min(5.0, ledger.available()))]
        if not ledger.reserve(label, 0.5 if profile.name == "deepseek" else 3.0):
            raise RuntimeError(f"{label} does not fit under the cap")
        started, ended, reason = runner.execute(argv, prompt, workspace.project, profile.environment(os.environ, workspace.config, key),
                                                out_dir, profile, None, clock, deadline_minutes=20)
        events, _ = trace_reader.read_events(out_dir / "trace.jsonl")
        results = [e for e in events if e.get("type") == "result"]
        last = results[-1] if results else {}
        usage = {m: common.usage_from_model_usage(u) for m, u in (last.get("modelUsage") or {}).items()}
        cost = profile.cost(usage, last.get("total_cost_usd") if profile.name == "claude" else None, started, ended)
        ledger.record(label, "judge", cost, reservation=label)
        if reason or not results:
            raise RuntimeError(f"{label} did not finish: {reason or 'no result'}")
        return last.get("result", ""), cost
    finally:
        workspace.remove()


def phase_paths(phase):
    root = runner.phase_dir(phase)
    return root, runner.Ledger(root / "ledger.json", runner.PHASES[phase]["cap"]), common.profile(runner.PHASES[phase]["profile"])


def calibrate(phase, really):
    root, ledger, profile = phase_paths(phase)
    examples = common.load_json(EXAMPLES_FILE)["groups"]
    if not really:
        print(f"would run {2 * len(examples)} calibration calls on {profile.name}")
        return 0
    passed = True
    results = []
    for judge in (1, 2):
        right = 0
        for group in examples:
            batch = [{"id": e["id"], "type": "reviewer", "text": e["text"]} for e in group["examples"]]
            random.Random(f"{judge}-{group['key'][:20]}").shuffle(batch)
            reply, _ = ask(profile, judge_prompt({"key": group["key"], "also_accepted": []}, batch), ledger, f"calibrate-{judge}")
            answers = {a["id"]: a for a in parse_json_reply(reply)["items"]}
            for example in group["examples"]:
                got = answers.get(example["id"], {}).get("raised")
                ok = (got == "finding") == example["match"]
                right += ok
                results.append({"judge": judge, "id": example["id"], "expected": example["match"], "got": got})
        print(f"judge {judge}: {right} of 12 examples right")
        passed &= right >= CALIBRATION_PASS
    common.write_json(root / "calibration.json", {"passed": passed, "results": results})
    return 0 if passed else 1


def load_trace(record):
    root = common.RUNS_DIR / ("rehearsal" if record["profile"] == "deepseek" else "pilot") / record["run_id"]
    ctx = trace_reader.RunContext(workspace="/nonexistent", plugin_dir="/nonexistent", config_dir="/nonexistent",
                                  profile=common.profile(record["profile"]))
    return trace_reader.read_trace(root / "trace.jsonl", ctx)


def judge(phase, case_ids, really):
    root, ledger, profile = phase_paths(phase)
    calibration = root / "calibration.json"
    if not calibration.exists() or not common.load_json(calibration)["passed"]:
        print("the judge has not passed its 12 examples")
        return 1
    cases = {c["id"]: c for c in common.load_cases()["cases"]}
    records = [r for r in runner.load_records(root) if r["status"] in ("counted", "excluded") and cases[r["case"]]["kind"] == "defect"]
    out = root / "judgments"
    wanted = case_ids or sorted({r["case"] for r in records})
    for case_id in wanted:
        target = out / f"{case_id}.json"
        existing = common.load_json(target) if target.exists() else {"keymap": {}, "answers": {}}
        case_records = [r for r in records if r["case"] == case_id and not any(
            v["run"] == r["run_id"] for v in existing["keymap"].values())]
        if not case_records:
            continue
        items, keymap = judge_items(case_records, cases, seed=f"{case_id}-{len(existing['keymap'])}")
        print(f"{case_id}: {len(case_records)} runs, {len(items)} items, {len(list(chunks(items)))} chunks per judge")
        if not really:
            continue
        for judge_number in (1, 2):
            order = list(items)
            random.Random(f"{case_id}-{judge_number}").shuffle(order)
            for batch in chunks(order):
                reply, _ = ask(profile, judge_prompt(cases[case_id], batch), ledger, f"judge-{case_id}-{judge_number}")
                for answer in parse_json_reply(reply)["items"]:
                    existing["answers"].setdefault(answer["id"], {})[str(judge_number)] = answer
        existing["keymap"].update(keymap)
        common.write_json(target, existing)
    return 0


def noise(phase, really):
    root, ledger, profile = phase_paths(phase)
    cases = {c["id"]: c for c in common.load_cases()["cases"]}
    index = common.load_json(common.CASES_DIR / "index.json")
    records = [r for r in runner.load_records(root) if r["status"] in ("counted", "excluded") and cases[r["case"]]["kind"] == "healthy"]
    sorters = 2 if profile.name == "deepseek" else 1
    out = root / "noise"
    for record in records:
        target = out / f"{record['run_id']}.json"
        if target.exists():
            continue
        case = cases[record["case"]]
        trace = load_trace(record)
        slice_note = ("This change is one part of a larger change; the rest of it is already on `main`, so code that "
                      "refers to the rest is expected." if case.get("slice") else "")
        prompt = NOISE_PROMPT.format(purpose=common.purpose(case, case["title"]), slice_note=slice_note, report=trace.final_text)
        print(f"{record['run_id']}: {sorters} sorter(s)")
        if not really:
            continue
        answers = []
        for sorter in range(1, sorters + 1):
            reply, _ = ask(profile, prompt, ledger, f"noise-{record['run_id']}-{sorter}", tools=("Read", "Grep", "Glob", "Bash"),
                           workspace_from=index[record["case"]])
            answers.append(parse_json_reply(reply))
        common.write_json(target, {"run": record["run_id"], "answers": answers})
    return 0


# ---------------------------------------------------------------------------------------------
# Report


def settled_answers(judgments, settled):
    """Merge two judges per item; return (answers by item, disagreements)."""
    merged, disagreements = {}, []
    for item_id, by_judge in judgments["answers"].items():
        if item_id in settled:
            merged[item_id] = settled[item_id]
            continue
        values = list(by_judge.values())
        fields = ("raised",) if "raised" in values[0] else ("kept", "shown")
        if len(values) == 2 and all(values[0].get(f) == values[1].get(f) for f in fields):
            merged[item_id] = values[0]
        else:
            disagreements.append(item_id)
    return merged, disagreements


def noise_counts(answers):
    """Agreed sort of one healthy run: false must/should-fix and false nits; real and rebuild counted apart."""
    counts = {"false_must_should": 0, "false_nits": 0, "real": 0, "rebuild": 0, "sorted": 0}
    first = answers[0]["findings"] if answers else []
    for finding in first:
        counts["sorted"] += 1
        cls = finding.get("class")
        if cls == "false":
            counts["false_nits" if finding.get("severity") == "nit" else "false_must_should"] += 1
        elif cls in ("real", "rebuild"):
            counts[cls] += 1
    return counts


def report(phase):
    root, ledger, profile = phase_paths(phase)
    cases = {c["id"]: c for c in common.load_cases()["cases"]}
    groups = {c: cases[c]["group"] for c in cases}
    records = runner.load_records(root)
    settled = common.load_json(root / "settled.json") if (root / "settled.json").exists() else {}
    stages_by = {}
    all_disagreements = []
    for path in sorted((root / "judgments").glob("*.json")):
        judgments = common.load_json(path)
        merged, disagreements = settled_answers(judgments, settled)
        all_disagreements += disagreements
        per_run = {}
        for item_id, where in judgments["keymap"].items():
            if item_id not in merged:
                continue
            per_run.setdefault(where["run"], []).append({"type": where["type"], **merged[item_id]})
        for run_id, items in per_run.items():
            stages_by[run_id] = stage_of_run(items)
    lines = [f"# {phase} results ({profile.name})", ""]
    counted = [r for r in records if r["status"] == "counted"]
    lines.append(f"Runs: {len(records)}; counted {len(counted)}; "
                 + "; ".join(f"{s} {sum(r['status'] == s for r in records)}" for s in ("void", "excluded", "usage_limit")))
    lines.append(f"Spent ${ledger.spent():.2f} of ${ledger.cap:.2f} (runs ${sum(e['cost'] for e in ledger.entries() if e['kind'] == 'run'):.2f}, "
                 f"judging ${sum(e['cost'] for e in ledger.entries() if e['kind'] == 'judge'):.2f})")
    lines += ["", "| Arm | Runs | Mean cost | Mean minutes | Mean tokens |", "|---|---|---|---|---|"]
    for arm in sorted({r["arm"] for r in records}):
        rs = [r for r in records if r["arm"] == arm and r["status"] != "usage_limit"]
        lines.append(f"| {arm} | {len(rs)} | ${mean(r['cost'] for r in rs):.3f} | {mean(r['minutes'] for r in rs):.1f} | "
                     f"{mean(r['total_tokens'] for r in rs) / 1e6:.2f}M |")
    lines += ["", "| Case | Arm | Runs judged | Raised | Kept | Shown | Found by main | Observation only | Severity given |",
              "|---|---|---|---|---|---|---|---|---|"]
    case_scores = {}
    for case_id in sorted(c for c in cases if cases[c]["kind"] == "defect"):
        for arm in ("3", "1", "open", "fix"):
            runs = [r for r in records if r["case"] == case_id and r["arm"] == arm and r["run_id"] in stages_by
                    and r["status"] == "counted"]
            if not runs:
                continue
            st = [stages_by[r["run_id"]] for r in runs]
            shares = case_shares(st)
            case_scores.setdefault(arm, {})[case_id] = shares
            lines.append(f"| {case_id} | {arm} | {len(st)} | {shares['raised']:.2f} | {shares['kept']:.2f} | {shares['shown']:.2f} | "
                         f"{sum(s['found_by_main'] for s in st)} | {sum(s['raised_observation_only'] for s in st)} | "
                         f"{', '.join(sorted({s['severity'] for s in st if s['severity']}))} (expected {cases[case_id]['expected_severity']}) |")
    lines.append("")
    for arm, scores in case_scores.items():
        for label, leave in (("all", ()), ("without soft keys", ("T2", "T4")),
                             ("without cases from the cutoff month", tuple(c for c in cases if cases[c].get("before_cutoff")))):
            g = group_scores(scores, groups, "shown", leave)
            lines.append(f"Arm {arm}, shown, {label}: set {set_score(g):.2f} over {len(g)} groups" if g else f"Arm {arm}: none")
    if "3" in case_scores and "1" in case_scores:
        result = three_find_more(group_scores(case_scores["3"], groups), group_scores(case_scores["1"], groups))
        lines.append(f"Three against one (shown): {result['gain_points']:+.1f} points, p = {result['p']:.3f}: {result['result']}")
    lines += ["", f"Judge disagreements to settle: {len(all_disagreements)}"]
    noise_rows = []
    for path in sorted((root / "noise").glob("*.json")):
        data = common.load_json(path)
        noise_rows.append((data["run"], noise_counts(data["answers"])))
    if noise_rows:
        lines += ["", "| Healthy run | Sorted | False must/should | False nits | Real | Rebuild |", "|---|---|---|---|---|---|"]
        for run_id, c in noise_rows:
            lines.append(f"| {run_id} | {c['sorted']} | {c['false_must_should']} | {c['false_nits']} | {c['real']} | {c['rebuild']} |")
    weekly = [r["weekly_utilization"] for r in records if r.get("weekly_utilization") and r["weekly_utilization"][0] is not None]
    if weekly:
        lines.append(f"\nWeekly limit seen in traces: from {min(w[0] for w in weekly):.2f} to {max(w[1] for w in weekly):.2f}")
    text = "\n".join(lines) + "\n"
    (root / "report.md").write_text(text)
    print(text)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["calibrate", "judge", "noise", "report"])
    parser.add_argument("--phase", required=True, choices=sorted(runner.PHASES))
    parser.add_argument("--cases", default="")
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if args.command == "calibrate":
        return calibrate(args.phase, args.run)
    if args.command == "judge":
        return judge(args.phase, [c for c in args.cases.split(",") if c], args.run)
    if args.command == "noise":
        return noise(args.phase, args.run)
    return report(args.phase)


if __name__ == "__main__":
    sys.exit(main())
