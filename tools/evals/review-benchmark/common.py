"""Shared pieces of the assistant-review benchmark: places, case lists, model profiles and prices.

No model calls happen here. The runner, builder and scorer import it.
"""
import datetime as dt
import hashlib
import json
import os
from abc import ABC, abstractmethod
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CASES_FILE = HERE / "cases.json"
HELDOUT_HASH_FILE = HERE / "heldout.sha256"

HOME = Path.home()
# Three separate folders, as the plan requires: tuning case repositories, tuning run output, and
# everything about held-out cases.
ROOT = HOME / ".local" / "share" / "assistant-review-benchmark"
CASES_DIR = ROOT / "cases"
RUNS_DIR = ROOT / "runs"
ANSWERS_DIR = ROOT / "answers"
HELDOUT_FILE = ANSWERS_DIR / "heldout.json"
# Each run reviews a throwaway copy under a neutral name, so the working directory the model sees
# says nothing about a benchmark, a case or an answer. Copies are deleted after the run.
WORKSPACES = HOME / ".local" / "share" / "review-ws"

DROPPED_DIRS = ("plugins", ".claude")
FORBIDDEN_FILES = (".mcp.json",)
SIZE_BAND = {"min_files": 4, "max_files": 9, "max_lines": 499}
GIT_READ_ONLY = ("diff", "show", "log", "grep", "blame", "status", "ls-files", "rev-parse")


def load_json(path):
    return json.loads(Path(path).read_text())


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n")
    os.replace(tmp, path)


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_cases(path=CASES_FILE):
    data = load_json(path)
    cases = data["cases"]
    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate case ids in {path}")
    for case in cases:
        for field in ("id", "kind", "group", "base", "head", "expected_diff"):
            if field not in case:
                raise ValueError(f"case {case.get('id')} lacks {field}")
        if case["kind"] not in ("defect", "healthy"):
            raise ValueError(f"case {case['id']} has unknown kind {case['kind']}")
        if case["kind"] == "defect" and not case.get("key"):
            raise ValueError(f"defect case {case['id']} has no answer key")
    return data


def matches(path, pattern):
    """A slice pattern names an exact path, a folder (ending in /), or a path suffix after a /."""
    if pattern.endswith("/"):
        return path.startswith(pattern) or ("/" + pattern) in ("/" + path)
    return path == pattern or path.endswith("/" + pattern)


def in_slice(path, slice_spec):
    if slice_spec is None:
        return True
    include = slice_spec.get("include")
    exclude = slice_spec.get("exclude") or []
    if include is not None and not any(matches(path, pattern) for pattern in include):
        return False
    return not any(matches(path, pattern) for pattern in exclude)


def dropped(path):
    parts = path.split("/")
    return parts[0] in DROPPED_DIRS or ".claude" in parts[:-1]


def purpose(case, title):
    """The purpose the reviewer is told: the title, or for a slice the title as one part of a change."""
    if case.get("slice") is None:
        return title
    return f"one part of: {title}; the rest is already on `main`"


# ---------------------------------------------------------------------------------------------
# Time

class Clock(ABC):
    @abstractmethod
    def now(self):
        """Return an aware UTC datetime."""


class SystemClock(Clock):
    def now(self):
        return dt.datetime.now(dt.timezone.utc)


# DeepSeek charges double on weekdays in these UTC hours (api-docs.deepseek.com, read 2026-12-20).
DEEPSEEK_PEAK_HOURS = ((1, 4), (6, 10))


def in_deepseek_peak(moment):
    moment = moment.astimezone(dt.timezone.utc)
    if moment.weekday() >= 5:
        return False
    hour = moment.hour + moment.minute / 60
    return any(start <= hour < end for start, end in DEEPSEEK_PEAK_HOURS)


def overlaps_deepseek_peak(start, end):
    step = dt.timedelta(minutes=5)
    moment = start
    while moment <= end:
        if in_deepseek_peak(moment):
            return True
        moment += step
    return in_deepseek_peak(end)


# ---------------------------------------------------------------------------------------------
# Tokens and prices

def empty_usage():
    return {"input": 0, "output": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}


def usage_from_model_usage(entry):
    """Convert one modelUsage entry of a result event into token counts."""
    write_total = entry.get("cacheCreationInputTokens", 0) or 0
    write_5m = entry.get("cacheCreationEphemeral5mInputTokens")
    write_1h = entry.get("cacheCreationEphemeral1hInputTokens")
    if write_5m is None and write_1h is None:
        write_5m, write_1h = write_total, 0
    return {"input": entry.get("inputTokens", 0) or 0, "output": entry.get("outputTokens", 0) or 0,
            "cache_read": entry.get("cacheReadInputTokens", 0) or 0,
            "cache_write_5m": write_5m or 0, "cache_write_1h": write_1h or 0}


def total_tokens(usage):
    return sum(usage.values())


# Streamed assistant events carry only a placeholder output count, so output is also estimated from the streamed
# text, thinking and tool input at about four characters a token; the larger figure counts.
CHARS_PER_TOKEN = 4
# A run or call that ends without a result event is booked at this multiple of its stream estimate, and never below
# what was reserved for it, because thinking that is not streamed is not counted at all.
STREAM_SAFETY = 2.0


def add_stream_event(per_message, event):
    """Fold one assistant event into per-message counts: one count per message id, since a message's content blocks
    arrive as separate events that repeat its usage."""
    if event.get("type") != "assistant":
        return
    message = event.get("message") or {}
    usage = message.get("usage") or {}
    entry = per_message.setdefault(message.get("id") or id(event), {
        "model": message.get("model", ""), "input": 0, "snapshot_output": 0, "chars": 0, "cache_read": 0,
        "cache_write_5m": 0, "cache_write_1h": 0})
    creation = usage.get("cache_creation") or {}
    write_1h = creation.get("ephemeral_1h_input_tokens") or 0
    write_5m = creation.get("ephemeral_5m_input_tokens")
    if write_5m is None:
        write_5m = max(0, (usage.get("cache_creation_input_tokens") or 0) - write_1h)
    entry["input"] = max(entry["input"], usage.get("input_tokens") or 0)
    entry["snapshot_output"] = max(entry["snapshot_output"], usage.get("output_tokens") or 0)
    entry["cache_read"] = max(entry["cache_read"], usage.get("cache_read_input_tokens") or 0)
    entry["cache_write_5m"] = max(entry["cache_write_5m"], write_5m)
    entry["cache_write_1h"] = max(entry["cache_write_1h"], write_1h)
    for part in message.get("content") or []:
        if not isinstance(part, dict):
            continue
        text = part.get("text") or part.get("thinking") or ""
        if part.get("type") == "tool_use":
            text = json.dumps(part.get("input") or {})
        entry["chars"] += len(text)


def stream_usage_by_model(per_message):
    by_model = {}
    for entry in per_message.values():
        usage = by_model.setdefault(entry["model"], empty_usage())
        usage["input"] += entry["input"]
        usage["output"] += max(entry["snapshot_output"], entry["chars"] // CHARS_PER_TOKEN)
        for name in ("cache_read", "cache_write_5m", "cache_write_1h"):
            usage[name] += entry[name]
    return by_model


# Opus 5.5 list price per million tokens, platform.claude.com, checked 2026-12-19.
OPUS_PRICES = {"input": 4.0, "output": 20.0, "cache_read": 0.2, "cache_write_5m": 5.0, "cache_write_1h": 8.0}
# DeepSeek Flash off-peak list price per million tokens, api-docs.deepseek.com, read 2026-12-20.
# A cache write is a cache miss, priced as input.
DEEPSEEK_PRICES = {"input": 0.15, "output": 0.60, "cache_read": 0.003, "cache_write_5m": 0.15, "cache_write_1h": 0.15}


def price(usage, prices):
    return sum(usage[name] * prices[name] for name in usage) / 1_000_000


# ---------------------------------------------------------------------------------------------
# Model profiles: how a run on one provider is started, limited and priced.

ENVIRONMENT_ALLOWLIST = ("PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "USER", "LOGNAME", "SHELL")
# Git reads no user or system configuration, no user ignore or attributes file, and only the file transport.
GIT_CONFINEMENT = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_ALLOW_PROTOCOL": "file",
                   "GIT_TERMINAL_PROMPT": "0", "GIT_PAGER": "cat", "PAGER": "cat", "GIT_CONFIG_COUNT": "2",
                   "GIT_CONFIG_KEY_0": "core.excludesFile", "GIT_CONFIG_VALUE_0": "/dev/null",
                   "GIT_CONFIG_KEY_1": "core.attributesFile", "GIT_CONFIG_VALUE_1": "/dev/null"}


def base_environment(source):
    environment = {name: source[name] for name in ENVIRONMENT_ALLOWLIST if name in source}
    environment.update(GIT_CONFINEMENT)
    environment["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    return environment


class ModelProfile(ABC):
    """One provider: its environment, spending stop, prices and start rules."""

    name = ""
    model = ""
    api_key_source = ""
    # A forbidden path or URL that was only attempted (blocked) voids a run on this profile.
    blocked_url_voids = True
    # Stop a run once its running cost from the stream passes this many dollars, priced by the hours it ran in, or None.
    cost_stop = None
    # Room kept under the cap for scoring (judging and noise sorting): a rate per run, over every scored run of the
    # phase so far and the runs about to start, less what scoring has already spent; and a fixed room once per phase.
    judge_reserve_per_run = 0.0
    judge_reserve_fixed = 0.0
    # Reserved for one probe call.
    probe_reserve = 0.0

    def config_dir(self, fresh_dir):
        """The settings folder a run uses: its own fresh one, or the login's default."""
        return fresh_dir if self.uses_fresh_config() else HOME / ".claude"

    @abstractmethod
    def environment(self, source, config_dir, key):
        """Return the child's environment."""

    @abstractmethod
    def uses_fresh_config(self):
        """True when every run gets its own empty settings folder."""

    @abstractmethod
    def spend_flags(self, budget):
        """Command-line flags that limit one run's spending."""

    @abstractmethod
    def cost(self, usage_by_model, reported_total, started, ended):
        """Return the list-price cost of a run in US dollars."""

    @abstractmethod
    def start_refusal(self, moment):
        """Return a reason not to start a run now, or None."""

    def expected_models(self):
        return {self.model}

    def accepts_model(self, name):
        return name in self.expected_models()

    def host_helper(self, name):
        """True for a model the host itself may use for side tasks, never for the review."""
        return False


class ClaudeProfile(ModelProfile):
    name = "claude"
    model = "claude-opus-5-5"
    api_key_source = "none"
    blocked_url_voids = True
    judge_reserve_per_run = 0.40
    judge_reserve_fixed = 1.50
    probe_reserve = 1.0

    def environment(self, source, config_dir, key):
        environment = base_environment(source)
        # The login lives in the default settings folder; user settings stay out through --setting-sources.
        environment["CLAUDE_CODE_SUBAGENT_MODEL"] = self.model
        return environment

    def uses_fresh_config(self):
        return False

    def spend_flags(self, budget):
        return ["--max-budget-usd", f"{budget:.2f}"]

    def cost(self, usage_by_model, reported_total, started, ended):
        if reported_total is not None:
            return reported_total
        return sum(price(usage, OPUS_PRICES) for usage in usage_by_model.values())

    def start_refusal(self, moment):
        return None

    def host_helper(self, name):
        return name.startswith("claude-haiku")


class DeepSeekProfile(ModelProfile):
    name = "deepseek"
    model = "deepseek-flash"
    api_key_source = "ANTHROPIC_API_KEY"
    blocked_url_voids = False
    # The plan's 10M-token stop counted cache reads, about 95% of the tokens and 10% of the cost, and cut runs off
    # before any reviewer returned; the parent session replaced it with this cost stop on 2026-12-21.
    cost_stop = 1.00
    # Scoring repeats 1 and 2 of the rehearsal (2 judges per item, 2 noise sorters per healthy run) cost $0.541 for 43
    # scored runs, $0.0126 a run; with 25% headroom, $0.016. The fixed room lets the last scorer call reserve its $0.50.
    judge_reserve_per_run = 0.016
    judge_reserve_fixed = 0.50
    probe_reserve = 0.05
    base_url = "https://api.deepseek.com/anthropic"
    keychain_service = "deepseek-api-key"
    # A run may last 30 minutes, so none starts within 30 minutes of a peak window.
    start_margin = dt.timedelta(minutes=30)

    def environment(self, source, config_dir, key):
        environment = base_environment(source)
        environment.update({
            "CLAUDE_CONFIG_DIR": str(config_dir),
            "ANTHROPIC_BASE_URL": self.base_url,
            "ANTHROPIC_API_KEY": key,
            "ANTHROPIC_MODEL": self.model,
            "ANTHROPIC_DEFAULT_OPUS_MODEL": self.model,
            "ANTHROPIC_DEFAULT_SONNET_MODEL": self.model,
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": self.model,
            "CLAUDE_CODE_SUBAGENT_MODEL": self.model,
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        })
        return environment

    def uses_fresh_config(self):
        return True

    def spend_flags(self, budget):
        # Claude Code would price DeepSeek as a Claude model and stop runs early, so the runner
        # limits DeepSeek runs by its own running cost instead.
        return []

    def cost(self, usage_by_model, reported_total, started, ended):
        factor = 2 if overlaps_deepseek_peak(started, ended) else 1
        return factor * sum(price(usage, DEEPSEEK_PRICES) for usage in usage_by_model.values())

    def start_refusal(self, moment):
        if overlaps_deepseek_peak(moment, moment + self.start_margin):
            return "DeepSeek peak hours (01:00-04:00 and 06:00-10:00 UTC, Monday to Friday)"
        return None


PROFILES = {profile.name: profile for profile in (ClaudeProfile(), DeepSeekProfile())}


def profile(name):
    try:
        return PROFILES[name]
    except KeyError:
        raise ValueError(f"unknown model profile {name}; choose from {sorted(PROFILES)}") from None
