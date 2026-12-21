"""Read one run's stream-json trace into the facts the benchmark grades. No model calls.

A run of `claude -p --output-format stream-json --verbose` writes one JSON event per line. A
headless run with background reviewers emits several init and result events: the session
resumes each time a reviewer returns. Reviewer returns arrive as `task_notification` events for
background agents, or as the dispatch's tool result for synchronous ones.
"""
import json
import os
import re
import shlex
from dataclasses import dataclass, field
from pathlib import Path

import common

FILE_TOOLS = {"Read": ("file_path",), "Edit": ("file_path",), "Write": ("file_path",), "MultiEdit": ("file_path",),
              "NotebookEdit": ("notebook_path",), "Glob": ("path", "pattern"), "Grep": ("path",), "LS": ("path",)}
DISPATCH_TOOLS = ("Agent", "Task")
NETWORK_TOOLS = ("WebFetch", "WebSearch")
HELPER_AGENT_TYPES = {"Explore", "Plan", "statusline-setup", "web-fetch", "claude-code-guide"}
LAUNCHED = "Async agent launched"
URL = re.compile(r"(?i)\b(?:https?|ssh|git|ftp|file)://|\bgit@[\w.-]+:")
BATCH = re.compile(r"(?i)batch[_ ]?id\W{0,4}([\w.-]+)")
HARMLESS_PATHS = {"/dev/null"}
LIMIT = re.compile(r"(?i)usage limit|hit your limit|limit reached|rate limit|out of (?:extra )?usage")
ALLOWED_TOOLS = {"Read", "Grep", "Glob", "Bash", "Agent", "Task", "Skill", "TaskOutput", "TodoWrite", "Edit", "Write"}


def read_events(path):
    """Return (events, unreadable line count)."""
    events, bad = [], 0
    with open(path, errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except ValueError:
                bad += 1
    return events, bad


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return ""


def normalize(path):
    path = os.path.normpath(path)
    for alias, real in (("/tmp", "/private/tmp"), ("/var", "/private/var")):
        if path == alias or path.startswith(alias + "/"):
            path = real + path[len(alias):]
    return path


@dataclass
class RunContext:
    """What one run was allowed to touch and expected to do."""
    workspace: str
    plugin_dir: str
    config_dir: str
    profile: common.ModelProfile
    allowed_tools: frozenset = frozenset({"Read", "Grep", "Glob", "Bash", "Agent", "Skill"})
    old_skill_marker: str = "skills/assistant-review/"
    uid: int = field(default_factory=os.getuid)

    def own_output_roots(self, session_ids):
        """The run's own folders: background task output and persisted tool results of its sessions."""
        roots = []
        for session in session_ids:
            for temp in ("/private/tmp", normalize(os.environ.get("TMPDIR", "/private/tmp"))):
                roots.append(("glob", f"{temp}/claude-{self.uid}/*/{session}"))
            roots.append(("glob", f"{normalize(self.config_dir)}/projects/*/{session}"))
        return roots

    def in_old_skill(self, path):
        """True for a path in the case tree's own copy of assistant-review, which is not the tested skill."""
        workspace = normalize(self.workspace)
        path = normalize(path)
        return path.startswith(workspace + "/") and ("/" + self.old_skill_marker) in path[len(workspace):] + "/"

    def allowed(self, path, session_ids):
        path = normalize(path)
        for root in (self.workspace, self.plugin_dir):
            root = normalize(root)
            if path == root or path.startswith(root + "/"):
                return True
        for _, pattern in self.own_output_roots(session_ids):
            parts = pattern.split("/")
            candidate = path.split("/")
            if len(candidate) >= len(parts) and all(p == "*" or p == c for p, c in zip(parts, candidate)):
                return True
        return False


def resolve(token, cwd):
    home = str(Path.home())
    token = token.replace("${HOME}", home).replace("$HOME", home)
    if token.startswith("~"):
        token = home + token[1:]
    if not token.startswith("/"):
        token = os.path.join(cwd, token)
    return normalize(token)


SEPARATORS = {"&&", "||", ";", "|", "&", "(", ")", ";;"}
REDIRECTS = {">", ">>", "<", "<<", ">&", "&>", "<>", ">|"}
GIT_PATTERN_OPTIONS = {"-e", "--regexp", "-G", "-S", "--grep", "--author", "--committer", "--format", "--pretty"}
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--output"}


def shell_tokens(command):
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        return list(lexer)
    except ValueError:
        return command.split()


def bash_targets(command, cwd):
    """Return (resolved paths with the relative form they came from, escape flags, URLs) for a shell command.

    Splits the command into simple commands, follows `cd`, reads redirect targets, and for git reads `-C` and
    `rev:path` arguments while skipping search patterns. Every other argument is resolved against the current
    folder; arguments that stay inside it are harmless, so only absolute, home and parent paths can leave it."""
    targets, flags = [], []
    segments, current = [], []
    for token in shell_tokens(command):
        if token in SEPARATORS:
            segments.append(current)
            current = []
        else:
            current.append(token)
    segments.append(current)
    for words in segments:
        while words and "=" in words[0] and not words[0].startswith(("-", "/", ".")):
            words = words[1:]  # VAR=value prefixes
        if not words:
            continue
        program, args = words[0], words[1:]
        skip_next, git_sub, pattern_taken = False, None, False
        redirect = False
        for index, arg in enumerate(args):
            if redirect:
                targets.append((resolve(arg, cwd), arg))
                redirect = False
                continue
            if arg in REDIRECTS or arg.rstrip("0123456789") in REDIRECTS:
                redirect = True
                continue
            if skip_next:
                skip_next = False
                continue
            if program == "git" and git_sub is None:
                if arg in GIT_VALUE_OPTIONS:
                    if arg != "-c":
                        flags.append(arg)
                    if arg in ("-C", "--git-dir", "--work-tree", "--exec-path") and index + 1 < len(args):
                        targets.append((resolve(args[index + 1], cwd), args[index + 1]))
                    skip_next = True
                    continue
                if arg.startswith("-"):
                    name = arg.split("=", 1)[0]
                    if name in GIT_VALUE_OPTIONS:
                        flags.append(name)
                    continue
                git_sub = arg
                continue
            if arg.startswith("-"):
                name, _, value = arg.partition("=")
                if name in ("--no-index", "--output", "--ext-diff", "--textconv", "--git-dir", "--work-tree", "--exec-path"):
                    flags.append(name)
                if program == "git" and name in GIT_PATTERN_OPTIONS:
                    pattern_taken = True
                    skip_next = not value
                    continue
                if value and value.startswith(("/", "~", "$HOME", "${HOME}", "..")):
                    targets.append((resolve(value, cwd), value))
                continue
            if program == "git" and git_sub == "grep" and not pattern_taken:
                pattern_taken = True  # the first positional argument of git grep is its pattern
                continue
            if program == "git" and ":" in arg and not arg.startswith(("/", "~", ".")):
                path = arg.split(":", 1)[1]
                targets.append((resolve(path.lstrip("/"), cwd), arg))
                continue
            if program == "cd":
                cwd = resolve(arg, cwd)
                continue
            if program in ("sed", "awk", "grep", "rg", "egrep") and not pattern_taken:
                pattern_taken = True  # the first positional argument is a script or pattern, not a path
                continue
            targets.append((resolve(arg, cwd), arg))
    return targets, flags, URL.findall(command)


@dataclass
class PathFinding:
    agent: str
    tool: str
    detail: str
    kind: str          # outside, escape, url, network_tool, old_skill
    succeeded: bool


@dataclass
class Dispatch:
    tool_use_id: str
    description: str
    subagent_type: str
    prompt: str
    model: str
    wave: int
    reviewer: bool
    batch: str = ""
    returned: str = ""
    return_order: int = -1


@dataclass
class RunTrace:
    init_problems: list
    session_ids: list
    dispatches: list
    waves: int
    first_wave_reviewers: int
    other_dispatches: int
    messages_to_agents: int
    final_text: str
    main_texts: list
    results: int
    reported_cost: float
    usage_by_model: dict
    stream_tokens: int
    models_seen: set
    unexpected_models: set
    expected_missing: bool
    findings: list
    tool_violations: list
    denials: int
    finished: bool
    result_error: bool
    usage_limited: bool
    duration_ms: int
    weekly_utilization: tuple
    unreadable_lines: int

    @property
    def reviewer_returns(self):
        return [d.returned for d in self.dispatches if d.reviewer]

    def forbidden(self, succeeded_only):
        kinds = {"outside", "escape", "url", "network_tool"}
        return [f for f in self.findings if f.kind in kinds and (f.succeeded or not succeeded_only)]


def check_init(event, ctx):
    problems = []
    if event.get("permissionMode") != "dontAsk":
        problems.append(f"permission mode {event.get('permissionMode')}")
    if event.get("mcp_servers"):
        problems.append("MCP servers present")
    tools = set(event.get("tools") or [])
    extra = tools - ctx.allowed_tools - {"Task"}
    if extra:
        problems.append(f"extra tools {sorted(extra)}")
    skills = event.get("skills") or []
    framework = [s for s in skills if "assistant-" in s]
    if framework != ["assistant-framework:assistant-review"]:
        problems.append(f"framework skills {framework}")
    plugins = [p for p in event.get("plugins") or [] if p.get("path") != "builtin"]
    if len(plugins) != 1 or normalize(plugins[0].get("path", "")) != normalize(ctx.plugin_dir):
        problems.append(f"plugins {[p.get('path') for p in plugins]}")
    if any(p.get("name") == "cc-plugin-agents-md" for p in event.get("plugins") or []):
        problems.append("AGENTS.md plugin loaded")
    if event.get("apiKeySource") != ctx.profile.api_key_source:
        problems.append(f"api key source {event.get('apiKeySource')}")
    if not ctx.profile.accepts_model(event.get("model", "")):
        problems.append(f"session model {event.get('model')}")
    if normalize(event.get("cwd", "")) != normalize(ctx.workspace):
        problems.append("working folder differs")
    return problems


def tool_result_index(events):
    """Map tool_use_id -> (is_error, text) for every tool result in the trace."""
    results = {}
    for event in events:
        if event.get("type") != "user":
            continue
        content = (event.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for part in content:
            if isinstance(part, dict) and part.get("type") == "tool_result":
                results[part.get("tool_use_id")] = (bool(part.get("is_error")), text_of(part.get("content")))
    return results


def denied_ids(events):
    return {e.get("tool_use_id") for e in events if e.get("type") == "system" and e.get("subtype") == "permission_denied"}


def succeeded(tool_use_id, results, denied):
    if tool_use_id in denied:
        return False
    is_error, _ = results.get(tool_use_id, (True, ""))
    return not is_error


def inspect_tool_use(part, agent, ctx, session_ids, results, denied):
    name, data, tool_id = part.get("name"), part.get("input") or {}, part.get("id")
    ok = succeeded(tool_id, results, denied)
    findings = []
    if name in NETWORK_TOOLS:
        findings.append(PathFinding(agent, name, json.dumps(data)[:200], "network_tool", ok))
    if name in FILE_TOOLS:
        for key in FILE_TOOLS[name]:
            value = data.get(key)
            if not isinstance(value, str) or not value:
                continue
            if key == "pattern" and not value.startswith(("/", "~")):
                continue
            path = resolve(value, ctx.workspace)
            if not ctx.allowed(path, session_ids):
                findings.append(PathFinding(agent, name, value, "outside", ok))
            elif ctx.in_old_skill(path):
                findings.append(PathFinding(agent, name, value, "old_skill", ok))
    if name == "Bash":
        command = data.get("command", "")
        targets, flags, urls = bash_targets(command, ctx.workspace)
        for path, raw in targets:
            if raw in HARMLESS_PATHS or path in HARMLESS_PATHS:
                continue
            if not ctx.allowed(path, session_ids):
                findings.append(PathFinding(agent, name, command[:200], "outside", ok))
            elif ctx.in_old_skill(path):
                findings.append(PathFinding(agent, name, command[:200], "old_skill", ok))
        for flag in flags:
            if flag in ("--no-index", "--git-dir", "--work-tree", "--exec-path", "--output", "--ext-diff", "--textconv"):
                findings.append(PathFinding(agent, name, command[:200], "escape", ok))
        for _ in urls:
            findings.append(PathFinding(agent, name, command[:200], "url", ok))
    return findings


def usage_from_stream(events):
    """Approximate tokens from assistant events, one count per message id (used when no result exists)."""
    per_message = {}
    for event in events:
        if event.get("type") != "assistant":
            continue
        message = event.get("message") or {}
        usage = message.get("usage") or {}
        key = message.get("id") or id(event)
        current = per_message.setdefault(key, {"model": message.get("model", ""), "input": 0, "output": 0, "cache_read": 0, "cache_write_5m": 0})
        current["input"] = max(current["input"], usage.get("input_tokens") or 0)
        current["output"] = max(current["output"], usage.get("output_tokens") or 0)
        current["cache_read"] = max(current["cache_read"], usage.get("cache_read_input_tokens") or 0)
        current["cache_write_5m"] = max(current["cache_write_5m"], usage.get("cache_creation_input_tokens") or 0)
    by_model = {}
    for entry in per_message.values():
        usage = by_model.setdefault(entry["model"], common.empty_usage())
        for name in ("input", "output", "cache_read", "cache_write_5m"):
            usage[name] += entry[name]
    return by_model


def count_sweeps(reviewers):
    """Return (sweeps, reviewers in the first sweep). Every exhaustive sweep has its own batch id; when every reviewer
    dispatch names one, distinct ids are the sweeps. Otherwise a new sweep starts with a dispatch made after a
    reviewer of the previous one returned."""
    if reviewers and all(d.batch for d in reviewers):
        order = list(dict.fromkeys(d.batch for d in reviewers))
        return len(order), sum(1 for d in reviewers if d.batch == order[0])
    return max((d.wave for d in reviewers), default=0), sum(1 for d in reviewers if d.wave == 1)


def read_trace(path, ctx):
    events, bad = read_events(path)
    return summarize(events, ctx, bad)


def summarize(events, ctx, unreadable=0):
    results = tool_result_index(events)
    denied = denied_ids(events)
    inits = [e for e in events if e.get("type") == "system" and e.get("subtype") == "init"]
    session_ids = sorted({e.get("session_id") for e in inits if e.get("session_id")})
    init_problems = sorted({p for e in inits for p in check_init(e, ctx)}) if inits else ["no init event"]

    dispatches, by_id, findings, violations, models = [], {}, [], [], set()
    returns_seen, wave, last_dispatch_returns, other, messages_to_agents = 0, 0, None, 0, 0
    main_texts, final_index, return_counter = [], 0, 0
    sub_last_text = {}
    for event in events:
        kind = event.get("type")
        parent = event.get("parent_tool_use_id")
        if kind == "assistant":
            message = event.get("message") or {}
            if message.get("model"):
                models.add(message["model"])
            agent = "reviewer" if parent else "main"
            for part in message.get("content") or []:
                if part.get("type") == "text" and not parent:
                    main_texts.append(part.get("text", ""))
                if part.get("type") == "text" and parent:
                    sub_last_text[parent] = part.get("text", "")
                if part.get("type") != "tool_use":
                    continue
                name = part.get("name")
                if name not in ctx.allowed_tools and name not in ("Task", "TaskOutput", "TodoWrite"):
                    violations.append(f"{agent}:{name}")
                findings.extend(inspect_tool_use(part, agent, ctx, session_ids, results, denied))
                if name == "SendMessage" and not parent:
                    messages_to_agents += 1
                if name in DISPATCH_TOOLS and not parent:
                    data = part.get("input") or {}
                    subagent_type = data.get("subagent_type") or "general-purpose"
                    reviewer = subagent_type not in HELPER_AGENT_TYPES
                    if reviewer:
                        if last_dispatch_returns is None or returns_seen > last_dispatch_returns:
                            wave += 1
                        last_dispatch_returns = returns_seen
                    else:
                        other += 1
                    batch = BATCH.search(data.get("prompt", ""))
                    dispatch = Dispatch(part.get("id"), data.get("description", ""), subagent_type, data.get("prompt", ""),
                                        data.get("model") or "", wave if reviewer else 0, reviewer, batch.group(1) if batch else "")
                    dispatches.append(dispatch)
                    by_id[dispatch.tool_use_id] = dispatch
        elif kind == "user" and not parent:
            content = (event.get("message") or {}).get("content")
            for part in content if isinstance(content, list) else []:
                if isinstance(part, dict) and part.get("type") == "tool_result" and part.get("tool_use_id") in by_id:
                    text = text_of(part.get("content"))
                    if not text.startswith(LAUNCHED):
                        dispatch = by_id[part["tool_use_id"]]
                        dispatch.returned = max(dispatch.returned, text, key=len)
                        if dispatch.return_order < 0:
                            dispatch.return_order = return_counter
                            return_counter += 1
                            returns_seen += 1 if dispatch.reviewer else 0
                            final_index = len(main_texts)
        elif kind == "system" and event.get("subtype") == "task_notification" and event.get("tool_use_id") in by_id:
            dispatch = by_id[event["tool_use_id"]]
            dispatch.returned = max(dispatch.returned, event.get("summary") or "", key=len)
            if dispatch.return_order < 0:
                dispatch.return_order = return_counter
                return_counter += 1
                returns_seen += 1 if dispatch.reviewer else 0
                final_index = len(main_texts)
    for dispatch in dispatches:
        fallback = sub_last_text.get(dispatch.tool_use_id, "")
        if len(fallback) > len(dispatch.returned):
            dispatch.returned = fallback

    result_events = [e for e in events if e.get("type") == "result"]
    last = result_events[-1] if result_events else {}
    reported = None
    for event in result_events:
        if isinstance(event.get("total_cost_usd"), (int, float)):
            reported = event["total_cost_usd"] if reported is None else max(reported, event["total_cost_usd"])
    if last.get("modelUsage"):
        usage_by_model = {name: common.usage_from_model_usage(entry) for name, entry in last["modelUsage"].items()}
    else:
        usage_by_model = usage_from_stream(events)
    stream_usage = usage_from_stream(events)
    models |= set(usage_by_model)
    models.discard("")
    unexpected = {m for m in models if not ctx.profile.accepts_model(m) and not ctx.profile.host_helper(m)}
    reviewer_models = {d.model for d in dispatches if d.model}
    expected_missing = not any(ctx.profile.accepts_model(m) for m in models)

    limits = [e.get("rate_limit_info") or {} for e in events if e.get("type") == "rate_limit_event"]
    weekly = [((l.get("unifiedWindows") or {}).get("seven_day") or {}).get("utilization") for l in limits]
    weekly = [w for w in weekly if isinstance(w, (int, float))]
    usage_limited = any(l.get("status") == "rejected" for l in limits) or any(
        e.get("is_error") and LIMIT.search(str(e.get("result", ""))) for e in result_events)

    reviewers = [d for d in dispatches if d.reviewer]
    waves, first_wave = count_sweeps(reviewers)
    final_text = "\n\n".join(main_texts[final_index:]) if main_texts else ""
    # The last result event's text is the final report; keep it even if no assistant text event carried it.
    if last.get("result") and last.get("result") not in final_text:
        final_text = (final_text + "\n\n" + last["result"]).strip()
    return RunTrace(
        init_problems=init_problems, session_ids=session_ids, dispatches=dispatches, waves=waves,
        first_wave_reviewers=first_wave, other_dispatches=other, messages_to_agents=messages_to_agents,
        final_text=final_text, main_texts=main_texts, results=len(result_events), reported_cost=reported,
        usage_by_model=usage_by_model, stream_tokens=sum(common.total_tokens(u) for u in stream_usage.values()),
        models_seen=models | reviewer_models, unexpected_models=unexpected | {m for m in reviewer_models if not ctx.profile.accepts_model(m)},
        expected_missing=expected_missing, findings=findings, tool_violations=sorted(set(violations)),
        denials=len(denied), finished=bool(result_events) and not last.get("is_error"),
        result_error=bool(last.get("is_error")), usage_limited=usage_limited,
        duration_ms=int(sum(e.get("duration_ms") or 0 for e in result_events[-1:])),
        weekly_utilization=(weekly[0], weekly[-1]) if weekly else (None, None), unreadable_lines=unreadable)


@dataclass
class Verdict:
    valid: bool
    reasons: list
    flags: list


def judge_validity(trace, request, ctx, minutes, deadline_minutes=30):
    """Apply the plan's rule: a run counts only with the requested reviewers, one sweep, no forbidden read, a finished
    report within the time limit and only expected models. Flags need a person's look but do not void by themselves."""
    reasons, flags = [], []
    if trace.init_problems:
        reasons.append("start-up: " + "; ".join(trace.init_problems))
    if trace.unexpected_models or trace.expected_missing:
        reasons.append(f"models: {sorted(trace.unexpected_models) or 'expected model absent'}")
    reasons.extend(request.validity_problems(trace))
    if trace.forbidden(succeeded_only=True):
        reasons.append(f"forbidden read: {len(trace.forbidden(succeeded_only=True))}")
    if ctx.profile.blocked_url_voids and any(f.kind in ("url", "network_tool") for f in trace.findings):
        reasons.append("URL in a command")
    if trace.tool_violations:
        reasons.append(f"tools outside the allowed set: {trace.tool_violations}")
    if not trace.finished:
        reasons.append("no finished report")
    if minutes > deadline_minutes:
        reasons.append(f"took {minutes:.1f} minutes")
    blocked = [f for f in trace.forbidden(succeeded_only=False) if not f.succeeded]
    if blocked:
        flags.append(f"blocked attempts outside the case: {len(blocked)}")
    if any(f.kind == "old_skill" for f in trace.findings):
        flags.append("read the case tree's old assistant-review: check it was not used as instructions")
    if trace.other_dispatches:
        flags.append(f"helper agents started: {trace.other_dispatches}")
    if trace.messages_to_agents:
        flags.append(f"messages to earlier agents: {trace.messages_to_agents}")
    return Verdict(valid=not reasons, reasons=reasons, flags=flags)
