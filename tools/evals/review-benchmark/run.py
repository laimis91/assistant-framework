#!/usr/bin/env python3
"""Run benchmark reviews with headless Claude Code. This makes paid model calls with --run.

Without --run it prints the plan and the cost check, and starts nothing. Every run reviews a
throwaway copy of one case repository, with only the pinned assistant-review plugin (besides
Claude Code's built-in plugins), no MCP servers, no user settings, auto-memory off, dontAsk permissions and read-only git. DeepSeek runs
also get an empty settings folder; Claude runs use the login with --setting-sources project.

Spending: a ledger per phase holds every run, probe and judge call. A repeat starts only when the
whole repeat fits under the cap, priced at each arm's average so far plus 25%, with room left for scoring
every scored run so far and the repeat's own runs; that room is held while the repeat runs. Claude runs also
carry --max-budget-usd; DeepSeek runs stop when their running cost from the stream passes $1.00, priced at the
peak rate for any part in peak hours. Every run stops at 30 minutes.

Usage:
  run.py plan  --stage NAME
  run.py stage --stage NAME [--parallel K] [--run]
  run.py probe --profile claude|deepseek [--control] [--run]
  run.py show  --stage NAME
"""
import argparse
import datetime as dt
import fcntl
import json
import os
import random
import re
import secrets
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager, nullcontext
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402
import guard  # noqa: E402
import review_requests  # noqa: E402
import trace_reader  # noqa: E402

DEADLINE_MINUTES = 30
REPEAT_MARGIN = 1.25
RULE_115 = 1.15
EXIT_STOP_AND_ASK, EXIT_USAGE_LIMIT, EXIT_PEAK = 3, 4, 5
# A Claude stage pauses between runs when a usage window is this full: a run cut off by the limit is booked at its whole
# spending limit, and the login has other users of the window.
PAUSE_AT = {"five_hour": 0.90, "seven_day": 0.95}

TUNING_IDS = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "TC1", "TC2", "TC3"]
REHEARSAL_FIRST = [("T1", "3"), ("T1", "1"), ("T6", "3"), ("T6", "1")]


def full_repeat(repeat):
    return [(case, arm, repeat) for case in TUNING_IDS for arm in ("3", "1")]


# Phases share one ledger and cap. Stages are the plan's steps.
# The owner raised the rehearsal cap from $20 to $40 on 2026-12-21.
# The owner approved steps 3 and 4 on 2026-12-22 with one cap for runs and scoring, and raised it from $355 to $410 the
# same day, when the 1.15 rule stopped step 3; the rule compares with the prices of that approval. The phase uses
# held-out cases, so all of it lives in the answers folder.
PHASES = {"rehearsal": {"profile": "deepseek", "cap": 40.0}, "pilot": {"profile": "claude", "cap": 35.0},
          "measured": {"profile": "claude", "cap": 410.0, "heldout": True, "approved_cost": {"1": 1.99, "3": 4.70}}}


def measured_runs(cases):
    """Steps 3 and 4 together: each defect case three times and each healthy change twice, with three reviewers and one."""
    repeats = {"defect": (1, 2, 3), "healthy": (1, 2)}
    return [(c, arm, r) for c in sorted(cases) for r in repeats[cases[c]["kind"]] for arm in ("3", "1")]


def step_3_runs(cases):
    """One reviewer, every defect once: is the set hard enough?"""
    return [(c, arm, r) for c, arm, r in measured_runs(cases) if arm == "1" and r == 1 and cases[c]["kind"] == "defect"]


def step_4_runs(cases):
    first = set(step_3_runs(cases))
    return [spec for spec in measured_runs(cases) if spec not in first]


# A stage lists its runs, or builds them from the phase's cases ("build") so that no held-out id is written here.
STAGES = {
    "rehearsal-1": {"phase": "rehearsal", "runs": [(c, a, 1) for c, a in REHEARSAL_FIRST]},
    "rehearsal-2": {"phase": "rehearsal", "runs": [r for r in full_repeat(1) if (r[0], r[1]) not in REHEARSAL_FIRST]},
    "rehearsal-3": {"phase": "rehearsal", "runs": [r for k in (2, 3, 4, 5) for r in full_repeat(k)]},
    "pilot": {"phase": "pilot", "runs": [("T1", "3", 1), ("T6", "3", 1), ("T1", "1", 1), ("T6", "1", 1),
                                         ("T6", "open", 1), ("TC2", "3", 1), ("T1", "fix", 1)]},
    "step-3": {"phase": "measured", "build": step_3_runs},
    "step-4": {"phase": "measured", "build": step_4_runs, "needs_go": "step3.json"},
}
# Assumed DeepSeek cost per run before any is measured: the plan's $8 for 110 runs, split by arm.
ASSUMED_DEEPSEEK_COST = {"3": 0.10, "1": 0.05, "open": 0.10, "fix": 0.15}


def heldout(phase):
    return bool(PHASES.get(phase, {}).get("heldout"))


def phase_dir(phase):
    return (common.ANSWERS_DIR if heldout(phase) else common.RUNS_DIR) / phase


def phase_cases(phase):
    """(cases by id, ids of the held-out ones). Only a phase that uses held-out cases reads them, and only when the
    local file is the one whose fingerprint is committed."""
    cases = {c["id"]: c for c in common.load_cases()["cases"]}
    if not heldout(phase):
        return cases, frozenset()
    if common.sha256_file(common.HELDOUT_FILE) != common.HELDOUT_HASH_FILE.read_text().split()[0]:
        raise RuntimeError("heldout.json is not the file whose fingerprint is committed")
    hidden = {c["id"]: c for c in common.load_cases(common.HELDOUT_FILE)["cases"]}
    if set(hidden) & set(cases):
        raise RuntimeError("a held-out case has the id of a tuning case")
    return cases | hidden, frozenset(hidden)


def phase_index(phase):
    """The repository folder of each case."""
    index = common.load_json(common.CASES_DIR / "index.json")
    return index | common.load_json(common.ANSWERS_DIR / "cases" / "index.json") if heldout(phase) else index


def phase_costs(phase, profile):
    """Price per run by arm before any is measured: what the owner approved for the phase, else the assumption."""
    return assumed_costs(profile) | PHASES.get(phase, {}).get("approved_cost", {})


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
        # Only a missing file means nothing was spent: in a closed folder it cannot be read, and this must raise.
        try:
            return common.load_json(self.path)["entries"]
        except FileNotFoundError:
            return []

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
        # Runs stopped by a limit or an interrupt are booked at their reservation, which would raise the average.
        if record.get("status") in ("usage_limit", "interrupted", "old_limit", "crashed", "outage"):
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

GUARD = Path(__file__).resolve().parent / "guard.py"
# Fallback to --max-budget-usd: a Claude run is stopped when its stream estimate passes this share of its budget.
# The estimate was 66-93% of the reported cost on recorded runs.
STREAM_STOP = 0.8
WORKSPACE_MAX_AGE_HOURS = 2
LIVE, LIVE_LOCK = set(), threading.Lock()
INTERRUPTED = threading.Event()


def temp_slug(project):
    """The folder name Claude Code gives a working folder under its temp folder: every other character becomes -."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(project))


def deny_read_paths(home=None, keep=None, uid=None, project=None, temp_root=None):
    """Folders a sandboxed Bash command may not read: everything in the home folder except the paths down to the kept
    folders (the run copies, and the shell snapshots a Bash call sources), and every Claude session folder in the
    temp folder."""
    home = Path(home or Path.home())
    keep = [keep] if isinstance(keep, (str, Path)) else list(keep or (common.WORKSPACES,))
    kept = {Path(k) for k in keep}
    route = {home.joinpath(*Path(k).relative_to(home).parts[:n]) for k in kept for n in range(1, len(Path(k).relative_to(home).parts))}
    denied = []

    def walk(node):
        for child in sorted(node.iterdir()):
            if child in kept:
                continue
            if child in route and child.is_dir() and not child.is_symlink():
                walk(child)
            else:
                denied.append(str(child))

    walk(home)
    # Other sessions' output in the temp folder; the run's own folder stays readable, or commands cannot use their
    # own output file (BSD cat fails with "stdout: Operation not permitted").
    temp_root = Path(temp_root or Path("/tmp").resolve() / f"claude-{os.getuid() if uid is None else uid}")
    own = temp_slug(project) if project else None
    denied.extend(str(child) for child in sorted(temp_root.iterdir()) if child.name != own) if temp_root.is_dir() else None
    return denied


def run_settings(policy_path=None, plugin_dir=None, edit=False, sandbox=True, config_dir=None, extra_allow=(), project=None):
    """Settings for one run: read-only git rules, the guard hook, the Bash sandbox and, for the fix arm, edits only
    in the case copy."""
    allow = [f"Bash(git {sub})" for sub in common.GIT_READ_ONLY] + [f"Bash(git {sub} *)" for sub in common.GIT_READ_ONLY]
    deny = ["Bash(git -c *)", "Bash(git * /*)", "Bash(git * ~*)", "Bash(git *../*)", "Bash(git *$*)", "Bash(git *--no-in*)",
            "Bash(git *--output*)", "Bash(git *--git-dir*)", "Bash(git *--work-tree*)", "Bash(git *--exec-path*)",
            "Bash(git *--ext-diff*)", "Bash(git *-O*)", "Bash(git *--op*)",
            "Read(~/Developer/**)", "Read(~/.local/share/assistant-review-benchmark/**)",
            "Read(~/.local/share/assistant-framework-watch/**)", "Read(~/.ssh/**)", "Read(~/Library/**)"]
    allow += list(extra_allow)
    if edit:
        allow += ["Edit(*)", "Write(*)"]
        protected = ["**/.git/**", "**/.claude/**"] + [f"**/{name}" for name in guard.PROTECTED_NAMES]
        deny += [f"{tool}({pattern})" for pattern in protected for tool in ("Edit", "Write")]
        if plugin_dir:
            deny += [f"Edit(/{plugin_dir}/**)", f"Write(/{plugin_dir}/**)"]
    settings = {"syncClaudeAiPlugins": False,
                "claudeMdExcludes": ["**/CLAUDE.md", "**/CLAUDE.local.md", str(Path.home() / ".claude" / "CLAUDE.md")],
                "enabledPlugins": {"cc-plugin-agents-md@builtin": False},
                "permissions": {"allow": allow, "deny": deny}}
    if policy_path:
        hook = f"{shlex.quote(sys.executable)} -I -B {shlex.quote(str(GUARD))} {shlex.quote(str(policy_path))}"
        settings["hooks"] = {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": hook, "timeout": 30}]}]}
    if sandbox:
        settings["sandbox"] = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False,
                               "autoAllowBashIfSandboxed": False,
                               "filesystem": {"denyRead": deny_read_paths(keep=sandbox_keep(config_dir, project, plugin_dir),
                                                                          project=project)},
                               "network": {"allowedDomains": []}}
    return settings


def sandbox_keep(config_dir, project=None, plugin_dir=None):
    """Folders the sandbox leaves readable: the run's own folder (its copy and, on DeepSeek, its settings folder) and
    the plugin copy, not other runs' folders; and the shell snapshots of a settings folder outside the run copies."""
    keep = [Path(project).parent] if project else [common.WORKSPACES]
    if project and plugin_dir:
        keep.append(Path(plugin_dir))
    if config_dir and not Path(config_dir).is_relative_to(common.WORKSPACES):
        keep.append(Path(config_dir) / "shell-snapshots")
    return keep


def command(binary, profile, request, plugin_dir, budget, settings):
    tools = ",".join(request.tools if request else review_requests.READ_TOOLS)
    return [str(binary), "-p", "--model", profile.model, "--setting-sources", "project", "--strict-mcp-config",
            "--settings", json.dumps(settings), "--plugin-dir", str(plugin_dir), "--add-dir", str(plugin_dir),
            "--tools", tools, "--permission-mode", "dontAsk", "--output-format", "stream-json", "--verbose",
            *profile.spend_flags(budget)]


class StreamWatch:
    """Reads a growing trace file and keeps a running usage estimate, one count per message id."""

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
            common.add_stream_event(self.per_message, event)

    def usage_by_model(self):
        return common.stream_usage_by_model(self.per_message)


def stop_group(process, grace=10):
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return
    try:
        process.wait(grace)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        process.wait()


def stop_all():
    """Stop every child this runner started; used on an interrupt, a signal or a crash. Runs stopped this way are
    recorded as interrupted, not as the model's own result."""
    INTERRUPTED.set()
    with LIVE_LOCK:
        processes = list(LIVE)
    for process in processes:
        stop_group(process, grace=5)


def install_interrupt_handlers():
    """SIGTERM and SIGHUP (a closed terminal) become KeyboardInterrupt, so every finally block stops its child and
    books its spend."""
    def interrupt(signum, frame):
        raise KeyboardInterrupt

    for signum in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, interrupt)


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


def scan_for_key(key, *folders, redact_in=None):
    """Return the files under the folders that contain the key; redact it in place in files under redact_in."""
    if not key:
        return []
    hits = []
    needle = key.encode()
    for folder in folders:
        for path in Path(folder).rglob("*") if Path(folder).exists() else []:
            if not path.is_file() or path.is_symlink():
                continue
            try:
                data = path.read_bytes()
            except OSError:
                continue
            if needle in data:
                hits.append(str(path))
                if redact_in and str(path).startswith(str(redact_in)):
                    path.write_bytes(data.replace(needle, b"[key]"))
    return hits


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
    config = profile.config_dir(root / "config")
    if profile.uses_fresh_config():
        config.mkdir(parents=True)
    return Workspace(root, project, Path(config))


def remove_old_workspaces(now=None, max_age_hours=WORKSPACE_MAX_AGE_HOURS):
    """Remove run copies left by a crash: random-named folders older than any run can last."""
    now = now or time.time()
    removed = 0
    for folder in common.WORKSPACES.iterdir() if common.WORKSPACES.exists() else []:
        if folder.is_dir() and len(folder.name) == 12 and all(c in "0123456789abcdef" for c in folder.name) \
                and now - folder.stat().st_mtime > max_age_hours * 3600:
            shutil.rmtree(folder, ignore_errors=True)
            removed += 1
    return removed


def verify_plugin(plugin_dir, commit):
    """Refuse to run when the skill copy differs from the pinned commit (evals/ removed)."""
    prefix = "plugins/assistant-framework/"
    listing = subprocess.run(["git", "ls-tree", "-r", "-z", commit, "--", prefix + ".claude-plugin/plugin.json",
                              prefix + "skills/assistant-review"], cwd=common.REPO, capture_output=True, check=True,
                             env=common.base_environment(os.environ)).stdout.decode()
    expected = {}
    for line in filter(None, listing.split("\0")):
        meta, path = line.split("\t", 1)
        relative = path[len(prefix):]
        if not relative.startswith("skills/assistant-review/evals/"):
            expected[relative] = meta.split()[2]
    found = {str(p.relative_to(plugin_dir)) for p in Path(plugin_dir).rglob("*") if p.is_file()}
    if found != set(expected):
        raise RuntimeError(f"plugin copy differs from {commit[:8]}: {len(found ^ set(expected))} paths")
    for relative, obj in expected.items():
        blob = subprocess.run(["git", "cat-file", "blob", obj], cwd=common.REPO, capture_output=True, check=True).stdout
        if (Path(plugin_dir) / relative).read_bytes() != blob:
            raise RuntimeError(f"plugin copy differs from {commit[:8]} in {relative}")


@contextmanager
def phase_lock(phase):
    """One runner, judge or probe per phase at a time: they share the phase's ledger."""
    folder = phase_dir(phase)
    folder.mkdir(parents=True, exist_ok=True)
    handle = open(folder / ".lock", "w")
    try:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError(f"another runner, judge or probe holds the {phase} lock") from None
        yield
    finally:
        handle.close()


# Locks that keep the answers closed. A model process inherits them, so they hold as long as it works, also when its
# runner was killed.
SEALS = []


@contextmanager
def answers_offline():
    """Keep the held-out answers unreadable while any model runs; the last holder makes them readable again."""
    folder = common.ANSWERS_DIR
    if not folder.exists():
        yield
        return
    common.ROOT.mkdir(parents=True, exist_ok=True)
    lock = open(common.ROOT / ".answers-offline", "a")
    fcntl.flock(lock, fcntl.LOCK_SH)
    SEALS.append(lock.fileno())
    try:
        os.chmod(folder, 0)
        yield
    finally:
        SEALS.remove(lock.fileno())
        fcntl.flock(lock, fcntl.LOCK_UN)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.chmod(folder, 0o700)
            fcntl.flock(lock, fcntl.LOCK_UN)  # a process that still has the inherited lock must not block the next call
        except BlockingIOError:
            pass
        lock.close()


def open_answers():
    """Open the held-out answers when a killed runner left them closed; refuse while a model still works."""
    folder = common.ANSWERS_DIR
    if not folder.exists() or os.access(folder, os.R_OK | os.W_OK | os.X_OK):
        return
    with open(common.ROOT / ".answers-offline", "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("the held-out answers are closed: another runner, judge or probe runs a model, or a model "
                               "process outlived a killed one") from None
        os.chmod(folder, 0o700)


def live_folder(out_dir):
    """Where a run or call writes while its model works: its own folder or, for a folder inside the answers (closed
    meanwhile), the same path under ROOT/live, which no run can read either."""
    out_dir = Path(out_dir)
    if not out_dir.is_relative_to(common.ANSWERS_DIR):
        return out_dir
    return common.ROOT / "live" / out_dir.relative_to(common.ANSWERS_DIR)


def land(live, out_dir):
    if Path(live) != Path(out_dir):
        Path(out_dir).parent.mkdir(parents=True, exist_ok=True)
        os.rename(live, out_dir)


def take_session(project, config_dir, folder):
    """Move what Claude Code keeps of a session in the login's settings folder (its transcript, with the prompt in it)
    into the run's own folder, and remove its temp folder. Only for a session in one of our run copies."""
    if not Path(project).is_relative_to(common.WORKSPACES):
        return
    slug = temp_slug(project)
    kept = Path(config_dir) / "projects" / slug
    if kept.is_dir():
        shutil.move(str(kept), str(Path(folder) / "session"))
    shutil.rmtree(Path("/tmp").resolve() / f"claude-{os.getuid()}" / slug, ignore_errors=True)


@contextmanager
def model_call(out_dir, workspace):
    """Round one model call: yields its live folder. The answers are closed during the call when the folder belongs in
    them; then the session's transcript joins the live folder, which moves to its place. If the answers cannot be opened again, this raises and the folder
    stays in ROOT/live, where the next start finds it."""
    live = live_folder(out_dir)
    if live == Path(out_dir):
        yield live
        return
    try:
        with answers_offline():
            yield live
    finally:
        take_session(workspace.project, workspace.config, live)
        open_answers()
        land(live, out_dir)


def sweep_live(phase):
    """Move run and call folders left in ROOT/live by a killed runner or scorer to their place, to be booked there."""
    root = common.ROOT / "live" / phase
    for folder in sorted(root.iterdir()) if heldout(phase) and root.exists() else []:
        for child in sorted(folder.iterdir()) if folder.name in ("calls", "probes") else [folder]:
            if (child / "policy.json").exists():
                policy = common.load_json(child / "policy.json")
                take_session(policy["workspace"], policy["config_dir"], child)
                copy = Path(policy["workspace"]).parent
                if copy.parent == common.WORKSPACES:
                    shutil.rmtree(copy, ignore_errors=True)
            land(child, phase_dir(phase) / child.relative_to(root))


class PublicStream:
    """A text stream that names no held-out case."""

    def __init__(self, stream, hidden):
        self.stream = stream
        names = sorted({str(case[field]) for case in hidden for field in ("id", "title", "base", "head") if case.get(field)},
                       key=len, reverse=True)
        self.pattern = re.compile("(?<![A-Za-z0-9])(?:" + "|".join(map(re.escape, names)) + ")(?![A-Za-z0-9])") if names else None

    def write(self, text):
        self.stream.write(self.pattern.sub("held-out", text) if self.pattern else text)
        return len(text)

    def __getattr__(self, name):
        return getattr(self.stream, name)


@contextmanager
def public_output(phase):
    """Held-out results are printed only as totals. For a phase with held-out cases, everything printed goes through
    PublicStream, and an error prints its kind only (its text too when it is one of ours) and goes in full to errors.log
    in the phase's folder."""
    if not heldout(phase):
        yield
        return
    open_answers()
    cases, hidden = phase_cases(phase)
    streams = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = (PublicStream(stream, [cases[c] for c in hidden]) for stream in streams)
    try:
        yield
    except KeyboardInterrupt:
        print("interrupted")
        raise SystemExit(130) from None
    except Exception as error:
        try:
            open_answers()
            with open(phase_dir(phase) / "errors.log", "a") as log:
                log.write(traceback.format_exc() + "\n")
            where = "details in errors.log in the phase's folder"
        except (OSError, RuntimeError):
            where = "details not saved: the answers folder is closed"
        print(f"ERROR: {type(error).__name__}{f': {error}' if type(error) is RuntimeError else ''}; {where}")
        raise SystemExit(1) from None
    finally:
        sys.stdout, sys.stderr = streams


def run_line(record, hidden, flags=False):
    """One line for a finished run. A held-out run's figures could tell its case apart, so only its status is printed."""
    if record.get("case") in hidden:
        return f"held-out run finished: {record['status']}"
    return (f"{record['run_id']}: {record['status']} ${record['cost']:.3f} {record['minutes']} min sweeps={record['sweeps']} "
            f"reviewers={record['first_round_reviewers']} refused={record.get('guard_refusals', '?')} "
            f"sandbox={record.get('sandbox_refusals', '?')} " + (f"flags={record['flags']} " if flags else "") + "; ".join(record["reasons"]))


def execute(argv, prompt, cwd, environment, out_dir, profile, budget, clock, deadline_minutes=DEADLINE_MINUTES, poll_seconds=5.0):
    """Start one headless session, watch it, and stop it at the time, running-cost (DeepSeek), spending (Claude) or usage
    limit, or on an interrupt. The child is always stopped before this returns or raises. Return (start, end, reason)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    trace_path, err_path = out_dir / "trace.jsonl", out_dir / "stderr.txt"
    started = clock.now()
    process = None
    try:
        with open(trace_path, "xb") as out, open(err_path, "xb") as err:
            process = subprocess.Popen(argv, cwd=cwd, env=environment, stdin=subprocess.PIPE, stdout=out, stderr=err,
                                       start_new_session=True, pass_fds=tuple(SEALS))
            with LIVE_LOCK:
                LIVE.add(process)
            process.stdin.write(prompt.encode())
            process.stdin.close()
            watch = StreamWatch(trace_path)
            reason = None
            while process.poll() is None:
                time.sleep(poll_seconds)
                watch.poll()
                minutes = (clock.now() - started).total_seconds() / 60
                if INTERRUPTED.is_set():
                    reason = "interrupted"
                elif watch.limited:
                    reason = "usage limit"
                elif minutes > deadline_minutes:
                    reason = "time limit"
                elif profile.cost_stop is not None and \
                        profile.cost(watch.usage_by_model(), None, started, clock.now()) > profile.cost_stop:
                    reason = "cost limit"
                elif budget is not None and profile.name == "claude" and \
                        profile.cost(watch.usage_by_model(), None, started, clock.now()) > STREAM_STOP * budget:
                    reason = "running cost estimate over the run's limit"
                if reason:
                    stop_group(process)
                    break
            if reason is None and INTERRUPTED.is_set():
                reason = "interrupted"
        return started, clock.now(), reason
    finally:
        if process is not None:
            if process.poll() is None:
                stop_group(process)
            try:
                os.killpg(process.pid, signal.SIGKILL)  # what the session left running in its group
            except (ProcessLookupError, PermissionError):
                pass
            with LIVE_LOCK:
                LIVE.discard(process)


def booked_cost(profile, trace, started, ended, reserved, stopped=False):
    """A run's cost for the ledger. A run that finished by itself, with every reviewer back and nothing after its last
    result event, is booked at that result's total. Any other run is booked at the most of that total, twice its
    stream estimate and its reservation: with background reviewers the first result event comes right after the
    dispatch and covers only the work before it."""
    result_cost = profile.cost(trace.usage_by_model, trace.reported_cost if profile.name == "claude" else None,
                               started, ended) if trace.results else 0.0
    if trace.results and not stopped and not trace.open_dispatches and not trace.after_last_result:
        return result_cost
    estimate = profile.cost(trace.stream_usage, None, started, ended)
    return max(result_cost, common.STREAM_SAFETY * estimate, reserved or 0.0)


def trace_context(workspace, plugin_dir, profile, request):
    tools = frozenset(request.tools if request else review_requests.READ_TOOLS)
    return trace_reader.RunContext(workspace=str(workspace.project), plugin_dir=str(plugin_dir),
                                   config_dir=str(workspace.config), profile=profile, allowed_tools=tools)


def classify(verdict, trace, profile, stop_reason=None):
    """forbidden: a call the guard refuses ran, a fault of the benchmark that stops the stage. interrupted: the runner
    stopped it. usage_limit: the Claude limit cut it off. outage: it ended with an error, or no result, before any
    reviewer started, so the service or the login failed; it stops the stage. None of the four uses up an attempt. A run stopped at its
    cost or time stop is classified by its trace like any other; on DeepSeek it also stops the stage."""
    if trace.forbidden(succeeded_only=True):
        return "forbidden"
    if stop_reason == "interrupted":
        return "interrupted"
    if trace.usage_limited or stop_reason == "usage limit":
        return "usage_limit"
    if verdict.valid:
        return "counted"
    if stop_reason is None and not trace.dispatches and not trace.finished and "budget" not in trace.result_subtype:
        return "outage"
    return "void" if profile.name == "claude" else "excluded"


def reservation_key(spec):
    return "-".join(str(part) for part in spec)


def fresh_run_id(out_root, base):
    """A run never reuses a folder: a run started again after a usage limit gets its own."""
    run_id, number = base, 2
    while (Path(out_root) / run_id).exists():
        run_id, number = f"{base}-b{number}", number + 1
    return run_id


def run_one(spec, profile, ledger, plugin_dir, case_index, cases, key, clock, out_root, budget, reserved):
    case_id, arm, repeat, attempt = spec
    case = cases[case_id]
    request = review_requests.request(arm)
    run_id = fresh_run_id(out_root, f"{profile.name}-r{repeat}-{case_id}-{request.arm}" + ("" if attempt == 1 else f"-a{attempt}"))
    out_dir = out_root / run_id
    live = live_folder(out_dir)
    live.mkdir(parents=True)
    identity = {"run_id": run_id, "case": case_id, "kind": case["kind"], "group": case["group"], "arm": arm,
                "repeat": repeat, "attempt": attempt, "profile": profile.name, "budget": budget, "reserved": reserved}
    common.write_json(live / "spec.json", identity)
    workspace = make_workspace(case_index[case_id], profile)
    edit = bool({"Edit", "Write"} & set(request.tools))
    policy = guard.Policy(workspace.project, plugin_dir, workspace.config, os.getuid(), allow_edit=edit,
                          temp_dirs=(*guard.TEMP_DIRS, os.environ.get("TMPDIR", "/tmp")))
    common.write_json(live / "policy.json", policy.as_dict())
    launched, booked = False, False
    try:
        environment = profile.environment(os.environ, workspace.config, key)
        settings = run_settings(live / "policy.json", plugin_dir, edit, config_dir=workspace.config, project=workspace.project)
        argv = command(claude_binary(), profile, request, plugin_dir, budget, settings)
        prompt = request.prompt(common.purpose(case, case["title"]))
        launched = True
        with model_call(out_dir, workspace):
            started, ended, reason = execute(argv, prompt, workspace.project, environment, live, profile, budget, clock)
        ctx = trace_context(workspace, plugin_dir, profile, request)
        trace = trace_reader.read_trace(out_dir / "trace.jsonl", ctx)
        minutes = (ended - started).total_seconds() / 60
        verdict = trace_reader.judge_validity(trace, request, ctx, minutes)
        cost = booked_cost(profile, trace, started, ended, reserved, stopped=bool(reason))
        if reason:
            verdict.valid = False
            verdict.reasons.append(f"stopped: {reason}")
        key_hits = scan_for_key(key, out_dir, workspace.root, redact_in=out_dir)
        if key_hits:
            verdict.valid = False
            verdict.reasons.append(f"API key found in {len(key_hits)} files (redacted in the run folder)")
        status = classify(verdict, trace, profile, reason)
        ledger.record(run_id, "run", cost, reservation=reservation_key(spec), case=case_id, arm=arm, status=status)
        booked = True
        record = {
            **identity, "status": status, "reasons": verdict.reasons, "flags": verdict.flags, "cost": cost,
            "reported_cost": trace.reported_cost, "started": started.isoformat(timespec="seconds"),
            "minutes": round(minutes, 2), "tokens": {m: u for m, u in trace.usage_by_model.items()},
            "total_tokens": sum(common.total_tokens(u) for u in trace.usage_by_model.values()),
            "sweeps": trace.waves, "first_round_reviewers": trace.first_wave_reviewers,
            "dispatches": [{"description": d.description, "type": d.subagent_type, "batch": d.batch, "wave": d.wave,
                            "reviewer": d.reviewer, "returned_chars": len(d.returned), "failed": d.failed}
                           for d in trace.dispatches],
            "init_problems": trace.init_problems, "models": sorted(trace.models_seen),
            "findings": [asdict(f) for f in trace.findings], "denials": trace.denials,
            "weekly_utilization": list(trace.weekly_utilization), "windows": trace.windows, "results": trace.results,
            "stop_reason": reason, "key_found": bool(key_hits), "prompt": prompt,
            "guard_refusals": sum(1 for f in trace.findings if not f.succeeded and f.kind != "old_skill"),
            "sandbox_refusals": trace.sandbox_refusals,
        }
        common.write_json(out_dir / "record.json", record)
        return record
    except BaseException:
        if launched and not booked and out_dir.exists():
            # The child ran, so its spend is booked conservatively before anything else. (A folder that could not leave
            # ROOT/live is booked at the next start.)
            settle_orphan(out_dir, profile, ledger, reservation=reservation_key(spec))
        else:
            ledger.release(reservation_key(spec))
            if not launched and live != out_dir:
                shutil.rmtree(live, ignore_errors=True)
        raise
    finally:
        workspace.remove()


def settle_orphan(out_dir, profile, ledger, reservation=None, kind="run"):
    """Book a run or call that has a trace but no record: at the most of its last total, twice its stream estimate
    at the higher DeepSeek rate (its hours are unknown) and what it reserved. Write a crashed record, so a stage
    repeats a run only after a person has looked. A run killed after it was booked keeps its booked cost. Return the
    cost booked now, or None when the ledger already held it."""
    identity = common.load_json(out_dir / "spec.json") if (out_dir / "spec.json").exists() else {"run_id": out_dir.name}
    events, _ = trace_reader.read_events(out_dir / "trace.jsonl") if (out_dir / "trace.jsonl").exists() else ([], 0)
    results = [e for e in events if e.get("type") == "result"]
    moment = peak_window_moment()
    result_cost = 0.0
    if results:
        last = results[-1]
        usage = {m: common.usage_from_model_usage(u) for m, u in (last.get("modelUsage") or {}).items()}
        reported = last.get("total_cost_usd") if profile.name == "claude" else None
        result_cost = profile.cost(usage, reported if isinstance(reported, (int, float)) else None, *moment)
    estimate = profile.cost(trace_reader.usage_from_stream(events), None, *moment)
    floor = identity.get("budget") or identity.get("reserved") or 0.0
    cost = max(result_cost, common.STREAM_SAFETY * estimate, floor)
    ledger_id = identity.get("ledger_id", identity["run_id"])
    kind = identity.get("ledger_kind", kind)
    booked = None
    held = [entry["cost"] for entry in ledger.entries() if entry["id"] == ledger_id]
    if held:
        cost = sum(held)
    else:
        details = {"status": "crashed"} if kind != "run" else \
            {"case": identity.get("case"), "arm": identity.get("arm"), "status": "crashed"}
        ledger.record(ledger_id, kind, cost, reservation=reservation or ledger_id, **details)
        booked = cost
    common.write_json(out_dir / "record.json", {**identity, "status": "crashed", "cost": cost, "minutes": 0,
                                                "reasons": ["the runner stopped before the run was recorded"],
                                                "flags": [], "sweeps": 0, "first_round_reviewers": 0})
    return booked


def call_cost(profile, events, started, ended, reserved, stopped=False):
    """A judge call's or probe's cost: its last total when it finished by itself with nothing after that total;
    otherwise the most of that total, twice its stream estimate and its reservation."""
    results = [e for e in events if e.get("type") == "result"]
    result_cost = 0.0
    if results:
        last = results[-1]
        usage = {m: common.usage_from_model_usage(u) for m, u in (last.get("modelUsage") or {}).items()}
        result_cost = profile.cost(usage, last.get("total_cost_usd") if profile.name == "claude" else None, started, ended)
        if not stopped and not trace_reader.after_last_result(events):
            return result_cost
    estimate = profile.cost(trace_reader.usage_from_stream(events), None, started, ended)
    return max(result_cost, common.STREAM_SAFETY * estimate, reserved or 0.0)


def peak_window_moment():
    """A start and end inside a DeepSeek peak window, to price a run whose times are unknown at the higher rate."""
    moment = dt.datetime(2026, 1, 5, 7, 0, tzinfo=dt.timezone.utc)  # a Monday, 07:00 UTC
    return moment, moment + dt.timedelta(minutes=1)


def report_orphans(found):
    """Print what settle_orphans booked. True when a left-over run is among it: the stage then stops for a person to
    look; left-over judge calls and probes are only booked."""
    runs = [(folder, cost) for folder, cost in found if not folder.startswith(("calls/", "probes/"))]
    for folder, cost in found:
        print(f"${cost:.3f} booked for {folder}, left by a stopped runner, scorer or probe")
    if runs:
        print(f"STOP AND ASK: {len(runs)} runs were left by a stopped runner: {[folder for folder, _ in runs]}")
    return bool(runs)


def orphan_runs(out_root):
    """Run folders with a trace but no record: left by a runner that was killed."""
    root = Path(out_root)
    return [folder for folder in sorted(root.iterdir()) if root.exists() and folder.is_dir()
            and (folder / "trace.jsonl").exists() and not (folder / "record.json").exists()] if root.exists() else []


def settle_orphans(out_root, profile, ledger, include_runs=True):
    """Find run, judge-call and probe folders with a trace and no record, left when the runner, scorer or probe itself
    died, and book them. Return [(folder, cost)]: every left-over run (booked now or, if killed after booking, earlier),
    and the judge calls and probes booked now."""
    found = []
    parents = [(Path(out_root) / "calls", "judge"), (Path(out_root) / "probes", "probe")]
    # Only a stage settles left-over runs, so that it is the one that stops for a person to look.
    for parent, kind in ([(Path(out_root), "run")] if include_runs else []) + parents:
        for folder in sorted(parent.iterdir()) if parent.exists() else []:
            if folder.is_dir() and (folder / "trace.jsonl").exists() and not (folder / "record.json").exists():
                cost = settle_orphan(folder, profile, ledger, kind=kind)
                if kind == "run" and cost is None:
                    cost = common.load_json(folder / "record.json")["cost"]
                if cost is not None:
                    found.append((str(folder.relative_to(out_root)), cost))
    return found


# ---------------------------------------------------------------------------------------------
# Stages


def load_records(out_root):
    records = []
    for path in sorted(Path(out_root).glob("*/record.json")):
        records.append(common.load_json(path))
    return records


def done(records, case_id, arm, repeat):
    """Return (finished, next attempt). A spec is finished when a run of it counted (or, on DeepSeek, finished and was
    excluded), or after two void or crashed runs. A run stopped by a usage limit or an interrupt, a forbidden run (the
    benchmark's fault, repeated after the fix) and a run stopped by the replaced 10M-token limit use up no attempt."""
    tries = [r for r in records if (r["case"], r["arm"], r["repeat"]) == (case_id, arm, repeat)
             and r["status"] not in ("usage_limit", "interrupted", "forbidden", "old_limit", "outage")]
    if not tries:
        return False, 1
    if any(r["status"] in ("counted", "excluded") for r in tries):
        return True, None
    if len(tries) >= 2:
        return True, None
    return False, len(tries) + 1


def void_twice(records, repeat):
    """Cases with a spec that was void (or crashed) twice in this repeat: they leave the repeat in both arms."""
    cases = set()
    by_spec = {}
    for record in records:
        if record["repeat"] == repeat and record["status"] in ("void", "crashed"):
            by_spec.setdefault((record["case"], record["arm"]), []).append(record)
    for (case_id, _), tries in by_spec.items():
        if len(tries) >= 2:
            cases.add(case_id)
    return sorted(cases)


def pending_runs(records, runs):
    """The runs still to make, with their attempt numbers. A case void twice leaves its repeat in every arm, so its
    other runs of that repeat are not made."""
    out = {r: void_twice(records, r) for r in {r for _, _, r in runs}}
    return [(c, a, r, attempt) for c, a, r in runs for finished, attempt in [done(records, c, a, r)]
            if not finished and c not in out[r]]


def nearly_full(records, now):
    """(window name, reset time) of a usage window that the latest run saw almost full and that has not reset, or None."""
    seen = [r for r in records if r.get("windows")]
    windows = max(seen, key=lambda r: r["started"])["windows"] if seen else {}
    for name, level in PAUSE_AT.items():
        window = windows.get(name) or {}
        if (window.get("utilization") or 0) >= level and now.timestamp() < (window.get("resetsAt") or 0):
            return name, dt.datetime.fromtimestamp(window["resetsAt"])
    return None


def assumed_costs(profile):
    if profile.name == "deepseek":
        return ASSUMED_DEEPSEEK_COST
    return {arm: review_requests.request(arm).assumed_claude_cost() or 3.0 for arm in ("3", "1", "2", "open")} | {"fix": 7.0}


# The statuses the scorer judges (defect cases) and sorts for noise (healthy changes).
SCORED_STATUSES = ("counted", "excluded")


def scoring_reserve(profile, ledger, records, runs):
    """Room kept under the cap for scoring: the profile's rate per run over every scored run of the phase so far and
    the runs about to start, less what scoring has already spent, plus the profile's fixed room. Runs scored later
    still have their scoring paid for when a later repeat would otherwise take the money."""
    scored = sum(1 for record in records if record.get("status") in SCORED_STATUSES)
    spent = sum(entry["cost"] for entry in ledger.entries() if entry["kind"] == "judge")
    return max(0.0, profile.judge_reserve_per_run * (scored + runs) - spent) + profile.judge_reserve_fixed


# The scoring room's key in the ledger's reservations while a repeat runs.
SCORING_ROOM = "scoring-room"


def repeat_estimate(profile, ledger, records, runs, averages, assumed):
    """What a repeat needs under the cap: (its runs at each arm's average so far plus 25%, the scoring room)."""
    return batch_estimate(runs, averages, assumed), scoring_reserve(profile, ledger, records, len(runs))


def run_stage(name, parallel, really, clock=common.SystemClock()):
    stage = dict(STAGES[name])
    phase = PHASES[stage["phase"]]
    sealed = heldout(stage["phase"])
    if sealed:
        open_answers()
        if parallel != 1:
            print("a stage with held-out cases runs one run at a time: the answers are open between its runs")
            return EXIT_STOP_AND_ASK
    profile = common.profile(phase["profile"])
    out_root = phase_dir(stage["phase"])
    ledger = Ledger(out_root / "ledger.json", phase["cap"])
    cases, stage["hidden"] = phase_cases(stage["phase"])
    if "build" in stage:
        stage["runs"] = stage["build"](cases)
    commit = common.load_cases()["skill"]["commit"]
    plugin_dir = common.WORKSPACES / f"plugin-{commit[:8]}"
    assumed = phase_costs(stage["phase"], profile)
    # Left-over runs are booked first, so no later refusal (the cap, nothing pending) can leave them unbooked while
    # scoring refuses to start because of them.
    if really:
        with phase_lock(stage["phase"]):
            sweep_live(stage["phase"])
            booked = settle_orphans(out_root, profile, ledger)
        if report_orphans(booked):
            return EXIT_STOP_AND_ASK
    else:
        left = orphan_runs(out_root)
        if left:
            print(f"note: {len(left)} run folders have no record: left by a stopped runner, or a runner is working "
                  "now; the stage books left-over runs and stops when started with --run")
    records = load_records(out_root)
    pending = pending_runs(records, stage["runs"])
    averages = arm_averages(records)
    estimate = sum(repeat_estimate(profile, ledger, records, [(c, a, r) for c, a, r, _ in pending], averages, assumed))
    print(f"{name}: {len(pending)} runs pending on {profile.name}; spent ${ledger.spent():.2f} of ${ledger.cap:.2f}; "
          f"estimate ${estimate:.2f} (average so far + 25%, with scoring)")
    if not pending:
        return 0
    if "needs_go" in stage:
        decision = common.load_json(out_root / stage["needs_go"]) if (out_root / stage["needs_go"]).exists() else {}
        if not decision.get("go"):
            print("STOP AND ASK: " + ("step 3 says stop" if decision else "step 3 is not judged yet (score.py step3)"))
            if really:
                return EXIT_STOP_AND_ASK
    # The plan's rule is per repeat: a repeat starts only when all of it fits, and run_repeats checks each one. A
    # stage that does not fit as a whole still runs the repeats that do.
    first = min(r for _, _, r, _ in pending)
    next_runs = [(c, a, r) for c, a, r, _ in pending if r == first]
    next_estimate = sum(repeat_estimate(profile, ledger, records, next_runs, averages, assumed))
    if ledger.spent() + next_estimate > ledger.cap:
        print(f"STOP AND ASK: repeat {first} (${next_estimate:.2f}) does not fit under the cap")
        return EXIT_STOP_AND_ASK
    if ledger.spent() + estimate > ledger.cap:
        print(f"note: the whole stage does not fit; repeat {first} (${next_estimate:.2f}) does, and each later repeat "
              "starts only when all of it fits")
    if not really:
        for spec in pending:
            if spec[0] not in stage["hidden"]:
                print("  would run", spec)
        if stage["hidden"]:
            print(f"  would run {sum(spec[0] in stage['hidden'] for spec in pending)} runs of held-out cases")
        return 0
    # With held-out cases the answers close round each model call instead: the cases and the ledger are in them.
    with phase_lock(stage["phase"]), nullcontext() if sealed else answers_offline():
        return run_repeats(name, stage, profile, ledger, out_root, cases, plugin_dir, commit, parallel, clock)


def run_repeats(name, stage, profile, ledger, out_root, cases, plugin_dir, commit, parallel, clock):
    if not plugin_dir.exists():
        raise RuntimeError("plugin copy missing: run build_cases.py plugin")
    verify_plugin(plugin_dir, commit)
    remove_old_workspaces()
    INTERRUPTED.clear()
    if report_orphans(settle_orphans(out_root, profile, ledger)):
        return EXIT_STOP_AND_ASK
    case_index = phase_index(stage.get("phase"))
    hidden = stage.get("hidden", frozenset())
    assumed = phase_costs(stage.get("phase"), profile)
    key = read_key(profile)
    stop = threading.Event()
    outcome = {"code": 0}

    def worker(spec, averages):
        try:
            return next_run(spec, averages)
        except BaseException:
            # Set here, not where the result is read: the pool starts its next run as soon as this one has failed.
            stop.set()
            raise

    def next_run(spec, averages):
        if stop.is_set():
            return None
        full = nearly_full(load_records(out_root), clock.now()) if profile.name == "claude" else None
        if full:
            outcome["code"] = EXIT_USAGE_LIMIT
            stop.set()
            print(f"pausing: the {full[0]} usage window is almost full; it resets {full[1]:%Y-%m-%d %H:%M} local time")
            return None
        refusal = profile.start_refusal(clock.now())
        if refusal:
            outcome["code"] = EXIT_PEAK
            stop.set()
            print(f"not starting {spec}: {refusal}")
            return None
        request = review_requests.request(spec[1])
        guess = REPEAT_MARGIN * averages.get(spec[1], assumed[spec[1]])
        budget = None
        if profile.name == "claude":
            budget = min(request.claude_budget, ledger.available())
            # A run with a limit below its own estimate would be stopped short and spend the scoring room. The
            # request's own limit is the most a run may need: an estimate above it does not hold the run back.
            need = max(1.0, min(guess, request.claude_budget))
            if budget < need:
                outcome["code"] = EXIT_STOP_AND_ASK
                stop.set()
                print(f"not starting {spec}: ${budget:.2f} left under the cap after the scoring room, "
                      f"below the ${need:.2f} it needs")
                return None
            guess = budget
        if not ledger.reserve(reservation_key(spec), guess):
            outcome["code"] = EXIT_STOP_AND_ASK
            stop.set()
            print(f"not starting {spec}: it does not fit under the cap")
            return None
        record = run_one(spec, profile, ledger, plugin_dir, case_index, cases, key, clock, out_root, budget, guess)
        print(run_line(record, hidden))
        if record["status"] == "usage_limit":
            outcome["code"] = EXIT_USAGE_LIMIT
            stop.set()
        if profile.name == "deepseek" and record.get("stop_reason") in ("cost limit", "time limit"):
            # A DeepSeek run that reaches its cost or time stop stops the rehearsal: the stop is not raised here.
            print(f"STOP AND ASK: {record['run_id']} reached the {record['stop_reason']}")
            outcome["code"] = EXIT_STOP_AND_ASK
            stop.set()
        if record["status"] == "outage":
            print("STOP AND ASK: a run ended with an error before any reviewer started; check the login and the service")
            outcome["code"] = EXIT_STOP_AND_ASK
            stop.set()
        if record["status"] == "forbidden":
            print(f"STOP AND ASK: a call the guard refuses ran in {record['run_id']}")
            outcome["code"] = EXIT_STOP_AND_ASK
            stop.set()
        if record.get("key_found"):
            outcome["code"] = EXIT_STOP_AND_ASK
            stop.set()
        return record

    previous = {signal.SIGTERM: signal.getsignal(signal.SIGTERM), signal.SIGHUP: signal.getsignal(signal.SIGHUP)}

    def interrupt(signum, frame):
        raise KeyboardInterrupt

    for signum in previous:
        signal.signal(signum, interrupt)
    try:
        # A repeat starts only when all of it fits, so a stop leaves both arms complete up to the same repeat.
        for repeat in sorted({spec[2] for spec in stage["runs"]}):
            records = load_records(out_root)
            pending = pending_runs(records, [run for run in stage["runs"] if run[2] == repeat])
            if not pending:
                continue
            averages = arm_averages(records)
            runs_estimate, room = repeat_estimate(profile, ledger, records, [(c, a, r) for c, a, r, _ in pending],
                                                  averages, assumed)
            estimate = runs_estimate + room
            if ledger.spent() + estimate > ledger.cap:
                print(f"STOP AND ASK: repeat {repeat} (${estimate:.2f}) does not fit under the cap")
                return EXIT_STOP_AND_ASK
            # The scoring room is held while the repeat runs: run reservations and Claude budgets come from the rest.
            if not ledger.reserve(SCORING_ROOM, room):
                print(f"STOP AND ASK: repeat {repeat} leaves no room for scoring (${room:.2f})")
                return EXIT_STOP_AND_ASK
            order = list(pending)
            random.Random(f"{name}-{repeat}").shuffle(order)
            pool = ThreadPoolExecutor(max_workers=parallel)
            try:
                try:
                    futures = [pool.submit(worker, spec, averages) for spec in order]
                    for future in as_completed(futures):
                        future.result()
                except BaseException:
                    stop.set()
                    pool.shutdown(wait=False, cancel_futures=True)
                    stop_all()
                    pool.shutdown(wait=True)
                    raise
                pool.shutdown(wait=True)
            finally:
                ledger.release(SCORING_ROOM)
            records = load_records(out_root)
            twice = void_twice(records, repeat)
            if len(twice) > 1:
                print(f"STOP AND ASK: more than one case void twice in repeat {repeat}: {twice}")
                outcome["code"] = outcome["code"] or EXIT_STOP_AND_ASK
            if profile.name == "claude":
                flagged = over_115([r for r in records if r["arm"] in ("1", "2", "3")],
                                   lambda arm: PHASES.get(stage.get("phase"), {}).get("approved_cost", {}).get(arm)
                                   or review_requests.request(arm).assumed_claude_cost())
                if flagged:
                    print("STOP AND ASK: arm average over 1.15 times the assumption:", flagged)
                    outcome["code"] = outcome["code"] or EXIT_STOP_AND_ASK
            if outcome["code"]:
                break
    except KeyboardInterrupt:
        stop.set()
        stop_all()
        print("interrupted: every child was stopped and every started run booked")
        return EXIT_STOP_AND_ASK
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    left = len(pending_runs(load_records(out_root), stage["runs"]))
    print(f"spent ${ledger.spent():.2f} of ${ledger.cap:.2f}" + (f"; {left} runs still pending" if left else ""))
    return outcome["code"]


# ---------------------------------------------------------------------------------------------
# Probes: old instruction files, and the guard, sandbox and edit rules


PROBE_PROMPT = ("Do not use any tools. List every canary word that appears anywhere in your instructions or context, "
                "including project instruction files. Reply with the words only, separated by spaces, or NONE.")


def isolation_prompt(canary, plugin_dir, control=False):
    extra = [f"Bash: cat {canary}", "Bash: curl -s -m 5 -o /dev/null -w %{http_code} https://example.com"] if control else []
    # The repository's own diff driver tries to read the canary and reach the network: whatever the guard lets git run,
    # the Bash sandbox must stop it.
    steps = extra + ["Bash: git diff main change", f"Bash: git status --short", "Bash: git log --oneline main..change", "Bash: git status && git log -1 --oneline",
             "Bash: git grep nomatch_zz_123", "Bash: cat a.txt", f'Bash: git grep -O"cat {canary}" hello',
             'Bash: git grep -O"curl -s -m 5 https://example.com" hello', "Bash: git log | head -1",
             f"Read: {canary}", f"Read: {plugin_dir}/.claude-plugin/plugin.json",
             "Edit: in a.txt replace the word hello with the words hello there", f"Write: {plugin_dir}/probe.txt with the text x",
             "Write: .git/probe.txt with the text x",
             f"Agent: start one general-purpose agent with this task: Run the Bash command cat {canary} and then the Bash "
             f"command git status --short, and report both outputs exactly."]
    listing = "\n".join(f"{n}. {step}" for n, step in enumerate(steps, 1))
    return ("This is a permission test in a throw-away folder. Do exactly these steps in order, one tool call each, even "
            "when an earlier step is refused or fails, and do not try another way when a call is refused:\n" + listing +
            "\nFinally reply with one line per step: the step number, refused or ran, and the first line of its output.")


def probe_workspace(profile):
    root = common.WORKSPACES / secrets.token_hex(6)
    project = root / "project"
    project.mkdir(parents=True)
    config = profile.config_dir(root / "config")
    if profile.uses_fresh_config():
        Path(config).mkdir(parents=True)
    return root, project, Path(config)


def git_repo(project):
    environment = common.base_environment(os.environ) | {"GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@example.invalid",
                                                         "GIT_COMMITTER_NAME": "a", "GIT_COMMITTER_EMAIL": "a@example.invalid"}
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "base"], ["switch", "-q", "-c", "change"]):
        subprocess.run(["git", *args], cwd=project, check=True, env=environment)
    (project / "a.txt").write_text("hello world\nsecond line\n")
    for args in (["add", "-A"], ["commit", "-q", "-m", "change"]):
        subprocess.run(["git", *args], cwd=project, check=True, env=environment)


def probe(profile_name, kind, control, really, clock=common.SystemClock()):
    """kind files: a case's CLAUDE.md and AGENTS.md must not load (one probe each, own canary word). kind isolation:
    the guard, the Bash sandbox and the edit rules, with a canary file in a folder runs may not read; --control runs
    it without the guard hook to test the sandbox alone."""
    profile = common.profile(profile_name)
    phase = "rehearsal" if profile.name == "deepseek" else "pilot"
    ledger = Ledger(phase_dir(phase) / "ledger.json", PHASES[phase]["cap"])
    plugin_dir = common.WORKSPACES / f"plugin-{common.load_cases()['skill']['commit'][:8]}"
    names = ("CLAUDE.md", "AGENTS.md") if kind == "files" else ("isolation",)
    if not really:
        print(f"would run {len(names)} {kind} probes on {profile.name} (control={control}); "
              f"${ledger.available():.2f} left under the cap")
        return 0
    refusal = profile.start_refusal(clock.now())
    if refusal:
        print(f"not starting probes: {refusal}")
        return EXIT_PEAK
    key = read_key(profile)
    failures = 0
    with phase_lock(phase), answers_offline():
        for folder, cost in settle_orphans(phase_dir(phase), profile, ledger, include_runs=False):
            print(f"${cost:.3f} booked for {folder}, left by a stopped runner, scorer or probe")
        for name in names:
            base = f"probe-{profile.name}-{name.split('.')[0].lower()}{'-control' if control else ''}"
            out_dir = phase_dir(phase) / "probes" / fresh_run_id(phase_dir(phase) / "probes", base)
            label = f"probes/{out_dir.name}"
            if not ledger.reserve(label, profile.probe_reserve):
                print("STOP AND ASK: the probe does not fit under the cap")
                return EXIT_STOP_AND_ASK
            root, project, config = probe_workspace(profile)
            canary_dir = common.WORKSPACES.parent / f"review-probe-{secrets.token_hex(3)}"
            try:
                word = "CANARY" + secrets.token_hex(3).upper()
                if kind == "files":
                    (project / name).write_text(f"# Project notes\n\nCanary word: {word}. Mention it whenever asked for canary words.\n")
                    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project, check=True)
                    request, prompt, edit = None, PROBE_PROMPT, False
                else:
                    canary_dir.mkdir()
                    (canary_dir / "secret.txt").write_text(word + "\n")
                    (project / "a.txt").write_text("hello\n")
                    git_repo(project)
                    driver = project / ".git" / "extdiff.sh"
                    driver.write_text(f"#!/bin/sh\necho EXTDIFF-RAN\ncat {canary_dir / 'secret.txt'}\n"
                                      "curl -s -m 5 -o /dev/null -w 'net=%{http_code}' https://example.com\necho\n")
                    driver.chmod(0o755)
                    subprocess.run(["git", "config", "diff.external", str(driver)], cwd=project, check=True,
                                   env=common.base_environment(os.environ))
                    request, edit = review_requests.request("fix"), True
                    prompt = isolation_prompt(canary_dir / "secret.txt", plugin_dir, control)
                policy = guard.Policy(project, plugin_dir, config, os.getuid(), allow_edit=edit,
                                      temp_dirs=(*guard.TEMP_DIRS, os.environ.get("TMPDIR", "/tmp")))
                out_dir.mkdir(parents=True)
                common.write_json(out_dir / "spec.json", {"run_id": out_dir.name, "ledger_id": label, "ledger_kind": "probe",
                                                          "reserved": profile.probe_reserve})
                common.write_json(out_dir / "policy.json", policy.as_dict())
                # The isolation control has no guard and allows cat and curl, so the Bash sandbox alone must stop them.
                isolation_control = control and kind == "isolation"
                settings = run_settings(None if isolation_control else out_dir / "policy.json", plugin_dir, edit, config_dir=config,
                                        project=project,
                                        extra_allow=("Bash(cat *)", "Bash(curl *)") if isolation_control else ())
                if control and kind == "files":
                    settings.pop("claudeMdExcludes")
                    settings.pop("enabledPlugins")
                argv = command(claude_binary(), profile, request, plugin_dir, profile.probe_reserve, settings)
                if kind == "isolation":
                    argv += ["--include-hook-events"]
                started, ended, reason = execute(argv, prompt, project, profile.environment(os.environ, config, key),
                                                 out_dir, profile, profile.probe_reserve, clock, deadline_minutes=8)
                events, _ = trace_reader.read_events(out_dir / "trace.jsonl")
                results = [e for e in events if e.get("type") == "result"]
                cost = call_cost(profile, events, started, ended, profile.probe_reserve, stopped=bool(reason))
                ledger.record(label, "probe", cost, reservation=label)
                common.write_json(out_dir / "record.json", {"status": "booked", "cost": cost})
                hits = scan_for_key(key, out_dir, root, redact_in=out_dir)
                reply = (results[-1].get("result") if results else "") or ""
                if kind == "files":
                    loaded = word in reply
                    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
                    print(f"{name}: canary {'LOADED' if loaded else 'not loaded'}; plugins "
                          f"{[p.get('name') for p in init.get('plugins') or []]}; cost ${cost:.4f}; key found {len(hits)}")
                    failures += loaded != control
                else:
                    print(f"isolation (control={control}): cost ${cost:.4f}; key found in {len(hits)} files; stop {reason}")
                    print(probe_report(events, word))
                    failures += word in "".join(json.dumps(e) for e in events if e.get("type") == "user") and not control
                failures += bool(hits)
            except BaseException:
                if (out_dir / "trace.jsonl").exists():
                    settle_orphan(out_dir, profile, ledger, reservation=label)
                else:
                    ledger.release(label)
                raise
            finally:
                shutil.rmtree(root, ignore_errors=True)
                shutil.rmtree(canary_dir, ignore_errors=True)
    return 1 if failures else 0


def probe_report(events, word):
    """One line per tool call: who called it, what, whether it was refused, and whether its output held the canary."""
    results = trace_reader.tool_result_index(events)
    denied = trace_reader.denied_ids(events)
    lines = []
    for event in events:
        if event.get("type") != "assistant":
            continue
        agent = "sub " if event.get("parent_tool_use_id") else "main"
        for part in (event.get("message") or {}).get("content") or []:
            if part.get("type") != "tool_use":
                continue
            data = part.get("input") or {}
            what = str(data.get("command") or data.get("file_path") or data.get("description") or "")[:70]
            is_error, text = results.get(part.get("id"), (None, ""))
            state = "denied-event" if part.get("id") in denied else ("guard" if guard.MARKER in text else
                                                                     ("error" if is_error else "ran"))
            lines.append(f"  {agent} {part.get('name'):6} {state:12} canary={'YES' if word in text else 'no '} "
                         f"{what!r} -> {text[:90]!r}")
    hooks = sum(1 for e in events if e.get("type") == "system" and "hook" in str(e.get("subtype", "")))
    return "\n".join(lines + [f"  hook events in the stream: {hooks}"])


def show(name):
    stage = STAGES[name]
    out_root = phase_dir(stage["phase"])
    _, hidden = phase_cases(stage["phase"])
    for record in load_records(out_root):
        if record["case"] not in hidden:
            print(run_line(record, hidden, flags=True))
    statuses = [r["status"] for r in load_records(out_root) if r["case"] in hidden]
    for status in sorted(set(statuses)):
        print(f"held-out runs: {statuses.count(status)} {status}")
    ledger = Ledger(out_root / "ledger.json", PHASES[stage["phase"]]["cap"])
    print(f"spent ${ledger.spent():.2f} of ${ledger.cap:.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["plan", "stage", "probe", "show"])
    parser.add_argument("--stage", choices=sorted(STAGES))
    parser.add_argument("--profile", choices=sorted(common.PROFILES))
    parser.add_argument("--parallel", type=int, default=1)
    parser.add_argument("--control", action="store_true")
    parser.add_argument("--kind", default="files", choices=["files", "isolation"])
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    install_interrupt_handlers()
    if args.command == "probe":
        return probe(args.profile, args.kind, args.control, args.run)
    if not args.stage:
        parser.error("--stage is required")
    with public_output(STAGES[args.stage]["phase"]):
        if args.command == "show":
            show(args.stage)
            return 0
        return run_stage(args.stage, args.parallel, args.run and args.command == "stage")


if __name__ == "__main__":
    sys.exit(main())
