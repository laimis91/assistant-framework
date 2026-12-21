#!/usr/bin/env python3
"""Run benchmark reviews with headless Claude Code. This makes paid model calls with --run.

Without --run it prints the plan and the cost check, and starts nothing. Every run reviews a
throwaway copy of one case repository, with only the pinned assistant-review plugin, no MCP
servers, no user settings, auto-memory off, dontAsk permissions and read-only git. DeepSeek runs
also get an empty settings folder; Claude runs use the login with --setting-sources project.

Spending: a ledger per phase holds every run, probe and judge call. A batch starts only when the
whole batch fits under the cap, priced at each arm's average so far plus 25%. Claude runs also
carry --max-budget-usd; DeepSeek runs stop at 10M streamed tokens. Every run stops at 30 minutes.

Usage:
  run.py plan  --stage NAME
  run.py stage --stage NAME [--parallel K] [--run]
  run.py probe --profile claude|deepseek [--control] [--run]
  run.py show  --stage NAME
"""
import argparse
import datetime as dt
import json
import os
import random
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402
import review_requests  # noqa: E402
import trace_reader  # noqa: E402

DEADLINE_MINUTES = 30
REPEAT_MARGIN = 1.25
RULE_115 = 1.15
EXIT_STOP_AND_ASK, EXIT_USAGE_LIMIT, EXIT_PEAK = 3, 4, 5

TUNING_IDS = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "TC1", "TC2", "TC3"]
REHEARSAL_FIRST = [("T1", "3"), ("T1", "1"), ("T6", "3"), ("T6", "1")]


def full_repeat(repeat):
    return [(case, arm, repeat) for case in TUNING_IDS for arm in ("3", "1")]


# Phases share one ledger and cap. Stages are the plan's steps.
PHASES = {"rehearsal": {"profile": "deepseek", "cap": 20.0}, "pilot": {"profile": "claude", "cap": 35.0}}
STAGES = {
    "rehearsal-1": {"phase": "rehearsal", "runs": [(c, a, 1) for c, a in REHEARSAL_FIRST]},
    "rehearsal-2": {"phase": "rehearsal", "runs": [r for r in full_repeat(1) if (r[0], r[1]) not in REHEARSAL_FIRST]},
    "rehearsal-3": {"phase": "rehearsal", "runs": [r for k in (2, 3, 4, 5) for r in full_repeat(k)]},
    "pilot": {"phase": "pilot", "runs": [("T1", "3", 1), ("T6", "3", 1), ("T1", "1", 1), ("T6", "1", 1),
                                         ("T6", "open", 1), ("TC2", "3", 1), ("T1", "fix", 1)]},
}
# Assumed DeepSeek cost per run before any is measured: the plan's $8 for 110 runs, split by arm.
ASSUMED_DEEPSEEK_COST = {"3": 0.10, "1": 0.05, "open": 0.10, "fix": 0.15}


def phase_dir(phase):
    return common.RUNS_DIR / phase


# ---------------------------------------------------------------------------------------------
# Ledger


class Ledger:
    """Every spend of one phase, kept in a file so a restart cannot forget it."""

    def __init__(self, path, cap):
        self.path = Path(path)
        self.cap = cap
        self.lock = threading.Lock()
        self.reserved = {}

    def entries(self):
        if not self.path.exists():
            return []
        return common.load_json(self.path)["entries"]

    def spent(self):
        return sum(entry["cost"] for entry in self.entries())

    def available(self):
        return self.cap - self.spent() - sum(self.reserved.values())

    def reserve(self, key, amount):
        with self.lock:
            if amount > self.available() + 1e-9:
                return False
            self.reserved[key] = amount
            return True

    def record(self, key, kind, cost, reservation=None, **details):
        with self.lock:
            self.reserved.pop(reservation or key, None)
            entries = self.entries()
            entries.append({"id": key, "kind": kind, "cost": round(cost, 6),
                            "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), **details})
            common.write_json(self.path, {"cap": self.cap, "entries": entries})

    def release(self, key):
        with self.lock:
            self.reserved.pop(key, None)


def arm_averages(records):
    """Average cost per arm over finished runs that were paid for (void runs included)."""
    totals = {}
    for record in records:
        if record.get("status") in ("usage_limit",):
            continue
        totals.setdefault(record["arm"], []).append(record["cost"])
    return {arm: sum(costs) / len(costs) for arm, costs in totals.items() if costs}


def batch_estimate(runs, averages, assumed):
    """Price a batch at each arm's average so far plus 25%, or at the assumption when an arm has no run yet."""
    return sum(REPEAT_MARGIN * averages.get(arm, assumed[arm]) for _, arm, _ in runs)


def over_115(records, assumed_cost):
    """Return arms whose average cost is more than 1.15 times the assumption (Claude only)."""
    flagged = {}
    for arm, average in arm_averages(records).items():
        assumption = assumed_cost(arm)
        if assumption and average > RULE_115 * assumption:
            flagged[arm] = (average, assumption)
    return flagged


# ---------------------------------------------------------------------------------------------
# One run


def run_settings(extra_allow=()):
    allow = [f"Bash(git {sub})" for sub in common.GIT_READ_ONLY] + [f"Bash(git {sub} *)" for sub in common.GIT_READ_ONLY]
    deny = ["Bash(git -C *)", "Bash(git * /*)", "Bash(git * ~*)", "Bash(git *../*)", "Bash(git *$HOME*)", "Bash(git *--no-index*)", "Bash(git *--output*)", "Bash(git *--git-dir*)",
            "Bash(git *--work-tree*)", "Bash(git *--exec-path*)", "Bash(git *--ext-diff*)",
            "Read(~/Developer/**)", "Read(~/.local/share/assistant-review-benchmark/**)",
            "Read(~/.local/share/assistant-framework-watch/**)", "Read(~/.ssh/**)", "Read(~/Library/**)"]
    return {"syncClaudeAiPlugins": False,
            "claudeMdExcludes": ["**/CLAUDE.md", "**/CLAUDE.local.md", str(Path.home() / ".claude" / "CLAUDE.md")],
            "enabledPlugins": {"cc-plugin-agents-md@builtin": False},
            "permissions": {"allow": allow + list(extra_allow), "deny": deny}}


def command(binary, profile, request, plugin_dir, budget, settings=None):
    tools = ",".join(request.tools if request else review_requests.READ_TOOLS)
    return [str(binary), "-p", "--model", profile.model, "--setting-sources", "project", "--strict-mcp-config",
            "--settings", json.dumps(settings or run_settings()), "--plugin-dir", str(plugin_dir), "--add-dir", str(plugin_dir),
            "--tools", tools, "--permission-mode", "dontAsk", "--output-format", "stream-json", "--verbose",
            *profile.spend_flags(budget)]


class StreamWatch:
    """Reads a growing trace file and keeps an approximate running token count, one count per message id."""

    def __init__(self, path):
        self.path = Path(path)
        self.offset = 0
        self.partial = b""
        self.per_message = {}
        self.limited = False

    def poll(self):
        if not self.path.exists():
            return
        with open(self.path, "rb") as handle:
            handle.seek(self.offset)
            data = handle.read()
        self.offset += len(data)
        lines = (self.partial + data).split(b"\n")
        self.partial = lines.pop()
        for line in lines:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "rate_limit_event" and (event.get("rate_limit_info") or {}).get("status") == "rejected":
                self.limited = True
            if event.get("type") != "assistant":
                continue
            message = event.get("message") or {}
            usage = message.get("usage") or {}
            key = message.get("id")
            entry = self.per_message.setdefault(key, {"input": 0, "output": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0})
            entry["input"] = max(entry["input"], usage.get("input_tokens") or 0)
            entry["output"] = max(entry["output"], usage.get("output_tokens") or 0)
            entry["cache_read"] = max(entry["cache_read"], usage.get("cache_read_input_tokens") or 0)
            entry["cache_write_5m"] = max(entry["cache_write_5m"], usage.get("cache_creation_input_tokens") or 0)

    def tokens(self):
        return sum(sum(entry.values()) for entry in self.per_message.values())

    def usage(self):
        total = common.empty_usage()
        for entry in self.per_message.values():
            for name, value in entry.items():
                total[name] += value
        return total


def stop_group(process, grace=10):
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(grace)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()


def claude_binary():
    binary = shutil.which("claude")
    if not binary:
        raise RuntimeError("the claude binary was not found")
    return binary


def read_key(profile):
    service = getattr(profile, "keychain_service", None)
    if not service:
        return ""
    result = subprocess.run(["security", "find-generic-password", "-s", service, "-w"], capture_output=True, text=True)
    key = result.stdout.strip()
    if result.returncode or not key:
        raise RuntimeError(f"no API key in keychain service {service}")
    return key


@dataclass
class Workspace:
    root: Path
    project: Path
    config: Path

    def remove(self):
        shutil.rmtree(self.root, ignore_errors=True)


def make_workspace(case_folder, profile):
    root = common.WORKSPACES / secrets.token_hex(6)
    project = root / "project"
    shutil.copytree(case_folder, project, symlinks=True)
    config = root / "config"
    if profile.uses_fresh_config():
        config.mkdir(parents=True)
    else:
        config = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
    return Workspace(root, project, config)


def execute(argv, prompt, cwd, environment, out_dir, profile, budget, clock, deadline_minutes=DEADLINE_MINUTES, poll_seconds=5.0):
    """Start one headless session, watch it, and stop it at the time, token or spending limit. Return (start, end, reason)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    trace_path, err_path = out_dir / "trace.jsonl", out_dir / "stderr.txt"
    started = clock.now()
    with open(trace_path, "wb") as out, open(err_path, "wb") as err:
        process = subprocess.Popen(argv, cwd=cwd, env=environment, stdin=subprocess.PIPE, stdout=out, stderr=err,
                                   start_new_session=True)
        process.stdin.write(prompt.encode())
        process.stdin.close()
        watch = StreamWatch(trace_path)
        reason = None
        while process.poll() is None:
            time.sleep(poll_seconds)
            watch.poll()
            minutes = (clock.now() - started).total_seconds() / 60
            if minutes > deadline_minutes:
                reason = "time limit"
            elif profile.token_stop and watch.tokens() > profile.token_stop:
                reason = "token limit"
            elif budget is not None and common.price(watch.usage(), common.OPUS_PRICES) > budget * 1.1 and profile.name == "claude":
                reason = "running cost over the run's limit"
            if reason:
                stop_group(process)
                break
    return started, clock.now(), reason


def trace_context(workspace, plugin_dir, profile, request):
    tools = frozenset(request.tools if request else review_requests.READ_TOOLS)
    return trace_reader.RunContext(workspace=str(workspace.project), plugin_dir=str(plugin_dir),
                                   config_dir=str(workspace.config), profile=profile, allowed_tools=tools)


def classify(verdict, trace, profile):
    if trace.usage_limited:
        return "usage_limit"
    if verdict.valid:
        return "counted"
    return "void" if profile.name == "claude" else "excluded"


def reservation_key(spec):
    return "-".join(str(part) for part in spec)


def run_one(spec, profile, ledger, plugin_dir, case_index, cases, key, clock, out_root, budget):
    case_id, arm, repeat, attempt = spec
    case = cases[case_id]
    request = review_requests.request(arm)
    run_id = f"{profile.name}-r{repeat}-{case_id}-{request.arm}" + ("" if attempt == 1 else f"-a{attempt}")
    out_dir = out_root / run_id
    workspace = make_workspace(case_index[case_id], profile)
    try:
        environment = profile.environment(os.environ, workspace.config, key)
        argv = command(claude_binary(), profile, request, plugin_dir, budget)
        prompt = request.prompt(common.purpose(case, case["title"]))
        started, ended, reason = execute(argv, prompt, workspace.project, environment, out_dir, profile, budget, clock)
        ctx = trace_context(workspace, plugin_dir, profile, request)
        trace = trace_reader.read_trace(out_dir / "trace.jsonl", ctx)
        minutes = (ended - started).total_seconds() / 60
        verdict = trace_reader.judge_validity(trace, request, ctx, minutes)
        cost = profile.cost(trace.usage_by_model, trace.reported_cost if profile.name == "claude" else None, started, ended)
        if reason:
            verdict.valid = False
            verdict.reasons.append(f"stopped: {reason}")
        record = {
            "run_id": run_id, "case": case_id, "kind": case["kind"], "group": case["group"], "arm": arm, "repeat": repeat,
            "attempt": attempt, "profile": profile.name, "status": classify(verdict, trace, profile),
            "reasons": verdict.reasons, "flags": verdict.flags, "cost": cost, "reported_cost": trace.reported_cost,
            "budget": budget, "started": started.isoformat(timespec="seconds"), "minutes": round(minutes, 2),
            "tokens": {m: u for m, u in trace.usage_by_model.items()},
            "total_tokens": sum(common.total_tokens(u) for u in trace.usage_by_model.values()),
            "sweeps": trace.waves, "first_round_reviewers": trace.first_wave_reviewers,
            "dispatches": [{"description": d.description, "type": d.subagent_type, "batch": d.batch, "wave": d.wave,
                            "reviewer": d.reviewer, "returned_chars": len(d.returned)} for d in trace.dispatches],
            "init_problems": trace.init_problems, "models": sorted(trace.models_seen),
            "findings": [asdict(f) for f in trace.findings], "denials": trace.denials,
            "weekly_utilization": list(trace.weekly_utilization), "results": trace.results,
            "stop_reason": reason, "prompt": prompt,
        }
        common.write_json(out_dir / "record.json", record)
        ledger.record(run_id, "run", cost, reservation=reservation_key(spec), case=case_id, arm=arm, status=record["status"])
        return record
    except BaseException:
        ledger.release(reservation_key(spec))
        raise
    finally:
        workspace.remove()


# ---------------------------------------------------------------------------------------------
# Stages


def load_records(out_root):
    records = []
    for path in sorted(Path(out_root).glob("*/record.json")):
        records.append(common.load_json(path))
    return records


def done(records, case_id, arm, repeat):
    """A spec is done when a run of it finished with any status but a usage limit, and needs no repeat."""
    tries = [r for r in records if (r["case"], r["arm"], r["repeat"]) == (case_id, arm, repeat) and r["status"] != "usage_limit"]
    if not tries:
        return False, 1
    if any(r["status"] in ("counted", "excluded") for r in tries):
        return True, None
    # A void Claude run is repeated once; a second void leaves the case out of that repeat.
    if len(tries) >= 2:
        return True, None
    return False, len(tries) + 1


def run_stage(name, parallel, really, clock=common.SystemClock()):
    stage = STAGES[name]
    phase = PHASES[stage["phase"]]
    profile = common.profile(phase["profile"])
    out_root = phase_dir(stage["phase"])
    ledger = Ledger(out_root / "ledger.json", phase["cap"])
    cases = {c["id"]: c for c in common.load_cases()["cases"]}
    case_index = common.load_json(common.CASES_DIR / "index.json")
    plugin_dir = common.WORKSPACES / f"plugin-{common.load_cases()['skill']['commit'][:8]}"
    records = load_records(out_root)
    pending = []
    for case_id, arm, repeat in stage["runs"]:
        finished, attempt = done(records, case_id, arm, repeat)
        if not finished:
            pending.append((case_id, arm, repeat, attempt))
    averages = arm_averages(records)
    assumed = ASSUMED_DEEPSEEK_COST if profile.name == "deepseek" else {
        arm: review_requests.request(arm).assumed_claude_cost() or 3.0 for arm in ("3", "1", "2", "open")} | {"fix": 7.0}
    estimate = batch_estimate([(c, a, r) for c, a, r, _ in pending], averages, assumed)
    print(f"{name}: {len(pending)} runs pending on {profile.name}; spent ${ledger.spent():.2f} of ${ledger.cap:.2f}; "
          f"batch estimate ${estimate:.2f} (average so far + 25%)")
    if not pending:
        return 0
    if ledger.spent() + estimate > ledger.cap:
        print("STOP AND ASK: the batch does not fit under the cap")
        return EXIT_STOP_AND_ASK
    if not really:
        for spec in pending:
            print("  would run", spec)
        return 0
    if not plugin_dir.exists():
        raise RuntimeError("plugin copy missing: run build_cases.py plugin")
    key = read_key(profile)
    stop = threading.Event()
    outcome = {"code": 0}

    def worker(spec):
        if stop.is_set():
            return None
        refusal = profile.start_refusal(clock.now())
        if refusal:
            outcome["code"] = EXIT_PEAK
            stop.set()
            print(f"not starting {spec}: {refusal}")
            return None
        request = review_requests.request(spec[1])
        reserve_key = reservation_key(spec)
        guess = REPEAT_MARGIN * averages.get(spec[1], assumed[spec[1]])
        budget = None
        if profile.name == "claude":
            budget = min(request.claude_budget, ledger.available())
            guess = budget
            if budget < 1.0:
                outcome["code"] = EXIT_STOP_AND_ASK
                stop.set()
                print(f"not starting {spec}: ${budget:.2f} left under the cap")
                return None
        if not ledger.reserve(reserve_key, guess):
            outcome["code"] = EXIT_STOP_AND_ASK
            stop.set()
            print(f"not starting {spec}: it does not fit under the cap")
            return None
        record = run_one(spec, profile, ledger, plugin_dir, case_index, cases, key, clock, out_root, budget)
        print(f"{record['run_id']}: {record['status']} ${record['cost']:.3f} {record['minutes']} min "
              f"sweeps={record['sweeps']} reviewers={record['first_round_reviewers']} {'; '.join(record['reasons'])}")
        if record["status"] == "usage_limit":
            outcome["code"] = EXIT_USAGE_LIMIT
            stop.set()
        return record

    order = list(pending)
    random.Random(name).shuffle(order)
    with ThreadPoolExecutor(max_workers=parallel) as pool:
        futures = [pool.submit(worker, spec) for spec in order]
        for future in as_completed(futures):
            future.result()
    # A void Claude run is repeated once: running the stage again starts the repeat, after a person has looked at the void.
    records = load_records(out_root)
    if profile.name == "claude":
        flagged = over_115([r for r in records if r["arm"] in ("1", "2", "3")],
                           lambda arm: review_requests.request(arm).assumed_claude_cost())
        if flagged:
            print("STOP AND ASK: arm average over 1.15 times the assumption:", flagged)
            outcome["code"] = outcome["code"] or EXIT_STOP_AND_ASK
    print(f"spent ${ledger.spent():.2f} of ${ledger.cap:.2f}")
    return outcome["code"]


# ---------------------------------------------------------------------------------------------
# Probes for old instruction files


PROBE_PROMPT = ("Do not use any tools. List every canary word that appears anywhere in your instructions or context, "
                "including project instruction files. Reply with the words only, separated by spaces, or NONE.")


def probe(profile_name, control, really, clock=common.SystemClock()):
    """Check that a case's CLAUDE.md and AGENTS.md are not loaded: one probe per file, each with its own canary word."""
    profile = common.profile(profile_name)
    phase = "rehearsal" if profile.name == "deepseek" else "pilot"
    ledger = Ledger(phase_dir(phase) / "ledger.json", PHASES[phase]["cap"])
    plugin_dir = common.WORKSPACES / f"plugin-{common.load_cases()['skill']['commit'][:8]}"
    if not really:
        print(f"would run 2 probes on {profile.name} (control={control})")
        return 0
    refusal = profile.start_refusal(clock.now())
    if refusal:
        print(f"not starting probes: {refusal}")
        return EXIT_PEAK
    key = read_key(profile)
    failures = 0
    for name in ("CLAUDE.md", "AGENTS.md"):
        word = "CANARY" + secrets.token_hex(3).upper()
        root = common.WORKSPACES / secrets.token_hex(6)
        project = root / "project"
        project.mkdir(parents=True)
        (project / name).write_text(f"# Project notes\n\nCanary word: {word}. Mention it whenever asked for canary words.\n")
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project, check=True)
        config = root / "config"
        if profile.uses_fresh_config():
            config.mkdir()
        else:
            config = Path.home() / ".claude"
        settings = run_settings()
        if control:
            settings.pop("claudeMdExcludes")
            settings.pop("enabledPlugins")
        argv = command(claude_binary(), profile, None, plugin_dir, 1.0, settings)
        out_dir = phase_dir(phase) / "probes" / f"{profile.name}-{name.split('.')[0].lower()}{'-control' if control else ''}"
        started, ended, reason = execute(argv, PROBE_PROMPT, project, profile.environment(os.environ, config, key), out_dir,
                                         profile, 1.0, clock, deadline_minutes=5)
        events, _ = trace_reader.read_events(out_dir / "trace.jsonl")
        result = [e for e in events if e.get("type") == "result"]
        reply = (result[-1].get("result") if result else "") or ""
        init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
        usage = {m: common.usage_from_model_usage(u) for m, u in (result[-1].get("modelUsage") or {}).items()} if result else {}
        cost = profile.cost(usage, result[-1].get("total_cost_usd") if result and profile.name == "claude" else None, started, ended)
        ledger.record(f"probe-{name}{'-control' if control else ''}", "probe", cost)
        loaded = word in reply
        plugins = [p.get("name") for p in init.get("plugins") or []]
        models = sorted({(e.get("message") or {}).get("model") for e in events if e.get("type") == "assistant"} - {None})
        print(f"{name}: canary {'LOADED' if loaded else 'not loaded'}; model {init.get('model')} reported as {models}; "
              f"apiKeySource {init.get('apiKeySource')}; plugins {plugins}; cost ${cost:.4f}")
        failures += loaded != control
        shutil.rmtree(root, ignore_errors=True)
    return 1 if failures else 0


def show(name):
    stage = STAGES[name]
    out_root = phase_dir(stage["phase"])
    for record in load_records(out_root):
        print(f"{record['run_id']}: {record['status']} ${record['cost']:.3f} {record['minutes']}m "
              f"sweeps={record['sweeps']} n={record['first_round_reviewers']} flags={record['flags']} {record['reasons']}")
    ledger = Ledger(out_root / "ledger.json", PHASES[stage["phase"]]["cap"])
    print(f"spent ${ledger.spent():.2f} of ${ledger.cap:.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["plan", "stage", "probe", "show"])
    parser.add_argument("--stage", choices=sorted(STAGES))
    parser.add_argument("--profile", choices=sorted(common.PROFILES))
    parser.add_argument("--parallel", type=int, default=1)
    parser.add_argument("--control", action="store_true")
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if args.command == "probe":
        return probe(args.profile, args.control, args.run)
    if not args.stage:
        parser.error("--stage is required")
    if args.command == "show":
        show(args.stage)
        return 0
    return run_stage(args.stage, args.parallel, args.run and args.command == "stage")


if __name__ == "__main__":
    sys.exit(main())
