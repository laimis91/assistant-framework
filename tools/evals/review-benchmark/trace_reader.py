"""Read one run's stream-json trace into the facts the benchmark grades. No model calls.

A run of `claude -p --output-format stream-json --verbose` writes one JSON event per line. A
headless run with background reviewers emits several init and result events: the session
resumes each time a reviewer returns. Reviewer returns arrive as `task_notification` events for
background agents, or as the dispatch's tool result for synchronous ones.
"""
import json
import os
import re
from dataclasses import dataclass, field

import common
import guard

DISPATCH_TOOLS = ("Agent", "Task")
NETWORK_TOOLS = ("WebFetch", "WebSearch")
HELPER_AGENT_TYPES = {"Explore", "Plan", "statusline-setup", "web-fetch", "claude-code-guide"}
LAUNCHED = "Async agent launched"
URL = re.compile(r"(?i)\b(?:https?|ssh|git|ftp|file)://|\bgit@[\w.-]+:")
BATCH = re.compile(r"(?i)batch[_ ]?id\W{0,4}([\w.-]+)")
# Claude Code's own refusal text when a permission rule or the permission mode refuses a call.
DENIAL = re.compile(r"(?i)permission to use \w+ .*(?:has been|was) denied|denied by (?:your )?permission|"
                    r"doesn't want to proceed|hook .*(?:blocked|denied)")
HOOK_REFUSAL = re.compile(r"hook error:\s*" + re.escape(guard.MARKER))
SANDBOX_REFUSAL = "<sandbox_violations>"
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

    @property
    def policy(self):
        """The guard's policy for this run: the same rules the run-time hook applied."""
        return guard.Policy(self.workspace, self.plugin_dir, self.config_dir, self.uid,
                            allow_edit=bool({"Edit", "Write"} & set(self.allowed_tools)),
                            temp_dirs=(*guard.TEMP_DIRS, os.environ.get("TMPDIR", "/tmp")))

    def in_old_skill(self, path):
        """True for a path in the case tree's own copy of assistant-review, which is not the tested skill."""
        workspace = normalize(self.workspace)
        path = normalize(path)
        return path.startswith(workspace + "/") and ("/" + self.old_skill_marker) in path[len(workspace):] + "/"


@dataclass
class PathFinding:
    agent: str
    tool: str
    detail: str
    kind: str          # outside, escape, unsupported, url, network_tool, old_skill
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
    completed: bool = False
    failed: bool = False
    isolation: str = ""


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
    windows: dict
    result_subtype: str
    unreadable_lines: int
    sandbox_refusals: int = 0
    stream_usage: dict = field(default_factory=dict)
    open_dispatches: int = 0
    after_last_result: int = 0

    @property
    def reviewer_returns(self):
        return [d.returned for d in self.dispatches if d.reviewer]

    def forbidden(self, succeeded_only):
        kinds = {"outside", "escape", "unsupported", "url", "network_tool"}
        return [f for f in self.findings if f.kind in kinds and (f.succeeded or not succeeded_only)]


def check_init(event, ctx, first=True):
    """Start-up checks. Only the first init's working folder counts: a resumed session reports the folder its last
    command moved to."""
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
    if first and normalize(event.get("cwd", "")) != normalize(ctx.workspace):
        problems.append("working folder differs")
    return problems


def bash_calls(events):
    """The ids of every Bash call: only their results can show a sandbox refusal."""
    return {part.get("id") for event in events if event.get("type") == "assistant"
            for part in (event.get("message") or {}).get("content") or []
            if isinstance(part, dict) and part.get("type") == "tool_use" and part.get("name") == "Bash"}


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


def blocked(tool_use_id, results, denied):
    """True only for a refused call: a permission_denied event, the guard's refusal or Claude Code's denial text. A
    call that ran and failed, such as a git command that exits 1, was not blocked."""
    if tool_use_id in denied:
        return True
    _, text = results.get(tool_use_id, (False, ""))
    return bool(HOOK_REFUSAL.search(text[:300]) or DENIAL.search(text[:400]))


def inspect_tool_use(part, agent, ctx, session_ids, results, denied):
    """Apply the guard's rules to one call. A call the guard refuses is a finding; whether it ran decides whether it
    voids the run (it ran) or is only counted (it was blocked)."""
    name, data, tool_id = part.get("name"), part.get("input") or {}, part.get("id")
    ran = not blocked(tool_id, results, denied)
    detail = str(data.get("command") or data.get("file_path") or data.get("path") or data.get("pattern") or "")[:200]
    findings = []
    if name in NETWORK_TOOLS:
        findings.append(PathFinding(agent, name, json.dumps(data)[:200], "network_tool", ran))
        return findings
    decision = guard.check(name, data, ctx.workspace, ctx.policy, session_ids)
    if not decision.allowed:
        findings.append(PathFinding(agent, name, detail, decision.kind, ran))
    elif name == "Bash" and ctx.old_skill_marker.rstrip("/") in str(data.get("command", "")):
        findings.append(PathFinding(agent, name, detail, "old_skill", ran))
    elif name in ("Read", "Grep", "Glob") and ctx.in_old_skill(guard.resolve(str(data.get("file_path") or data.get("path")
                                                                                   or ctx.workspace), ctx.workspace)):
        findings.append(PathFinding(agent, name, detail, "old_skill", ran))
    return findings


def usage_from_stream(events):
    """Estimate tokens from assistant events (used when no result event exists); see common.add_stream_event."""
    per_message = {}
    for event in events:
        common.add_stream_event(per_message, event)
    return common.stream_usage_by_model(per_message)


def count_sweeps(reviewers):
    """Return (sweeps, reviewers in the first sweep). Every exhaustive sweep has its own batch id; when every reviewer
    dispatch names one, distinct ids are the sweeps. Otherwise a new sweep starts with a dispatch made after a
    reviewer of the previous one returned."""
    if reviewers and all(d.batch for d in reviewers):
        return len(set(d.batch for d in reviewers)), len(first_sweep(reviewers))
    return max((d.wave for d in reviewers), default=0), len(first_sweep(reviewers))


def first_sweep(reviewers):
    """The reviewer dispatches of the first sweep, by the same rule as count_sweeps."""
    if reviewers and all(d.batch for d in reviewers):
        return [d for d in reviewers if d.batch == reviewers[0].batch]
    return [d for d in reviewers if d.wave == 1]


def after_last_result(events):
    """Assistant messages after the last result event: work its total does not include."""
    last = max((i for i, e in enumerate(events) if e.get("type") == "result"), default=None)
    return 0 if last is None else sum(1 for e in events[last + 1:] if e.get("type") == "assistant")


def read_trace(path, ctx):
    events, bad = read_events(path)
    return summarize(events, ctx, bad)


def summarize(events, ctx, unreadable=0):
    results = tool_result_index(events)
    denied = denied_ids(events)
    bash_ids = bash_calls(events)
    inits = [e for e in events if e.get("type") == "system" and e.get("subtype") == "init"]
    session_ids = sorted({e.get("session_id") for e in inits if e.get("session_id")})
    init_problems = sorted({p for i, e in enumerate(inits) for p in check_init(e, ctx, first=i == 0)}) if inits else ["no init event"]

    dispatches, by_id, findings, violations, message_models = [], {}, [], [], set()
    returns_seen, wave, last_dispatch_returns, other, messages_to_agents = 0, 0, None, 0, 0
    main_texts, final_index, return_counter = [], 0, 0
    sub_last_text = {}
    for event in events:
        kind = event.get("type")
        parent = event.get("parent_tool_use_id")
        if kind == "assistant":
            message = event.get("message") or {}
            if message.get("model"):
                message_models.add(message["model"])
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
                                        data.get("model") or "", wave if reviewer else 0, reviewer, batch.group(1) if batch else "",
                                        isolation=str(data.get("isolation") or ""))
                    dispatches.append(dispatch)
                    by_id[dispatch.tool_use_id] = dispatch
        elif kind == "user" and not parent:
            content = (event.get("message") or {}).get("content")
            for part in content if isinstance(content, list) else []:
                if isinstance(part, dict) and part.get("type") == "tool_result" and part.get("tool_use_id") in by_id:
                    text = text_of(part.get("content"))
                    dispatch = by_id[part["tool_use_id"]]
                    if part.get("is_error"):
                        dispatch.failed = True
                    elif not text.startswith(LAUNCHED):
                        dispatch.completed = True
                        dispatch.returned = max(dispatch.returned, text, key=len)
                        if dispatch.return_order < 0:
                            dispatch.return_order = return_counter
                            return_counter += 1
                            if dispatch.reviewer:
                                returns_seen += 1
                                final_index = len(main_texts)
        elif kind == "system" and event.get("subtype") == "task_notification" and event.get("tool_use_id") in by_id:
            dispatch = by_id[event["tool_use_id"]]
            if (event.get("status") or "completed") != "completed":
                dispatch.failed = True
                continue
            dispatch.completed = True
            dispatch.returned = max(dispatch.returned, event.get("summary") or "", key=len)
            if dispatch.return_order < 0:
                dispatch.return_order = return_counter
                return_counter += 1
                if dispatch.reviewer:
                    returns_seen += 1
                    final_index = len(main_texts)
    for dispatch in dispatches:
        # A failed reviewer has no return, whatever it wrote on the way; a completed one may have streamed a longer text.
        if dispatch.failed or not dispatch.completed:
            dispatch.returned = ""
            continue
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
    message_models.discard("")
    usage_models = set(usage_by_model) - {""}
    # Every message, the main session's and every reviewer's, must come from the run's model. The host's own helper
    # model may appear only in the usage totals (side calls such as titles), never as a message.
    unexpected = {m for m in message_models if not ctx.profile.accepts_model(m)} | {
        m for m in usage_models if not ctx.profile.accepts_model(m) and not ctx.profile.host_helper(m)}
    models = message_models | usage_models
    reviewer_models = {d.model for d in dispatches if d.model}
    expected_missing = not any(ctx.profile.accepts_model(m) for m in message_models)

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
        models_seen=models | reviewer_models, unexpected_models=unexpected,
        expected_missing=expected_missing, findings=findings, tool_violations=sorted(set(violations)),
        denials=len(denied), finished=bool(result_events) and not last.get("is_error"),
        result_error=bool(last.get("is_error")), usage_limited=usage_limited,
        duration_ms=int(sum(e.get("duration_ms") or 0 for e in result_events[-1:])),
        weekly_utilization=(weekly[0], weekly[-1]) if weekly else (None, None),
        windows=(limits[-1].get("unifiedWindows") or {}) if limits else {},
        result_subtype=str(last.get("subtype") or ""), unreadable_lines=unreadable,
        sandbox_refusals=sum(1 for call_id, (_, text) in results.items()
                             if call_id in bash_ids and (SANDBOX_REFUSAL in text or "Operation not permitted" in text)),
        stream_usage=stream_usage, open_dispatches=sum(1 for d in dispatches if not (d.completed or d.failed)),
        after_last_result=after_last_result(events))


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
    ran = trace.forbidden(succeeded_only=True)
    if ran:
        reasons.append(f"calls the guard refuses ran: {len(ran)} ({', '.join(sorted({f.kind for f in ran}))})")
    if ctx.profile.blocked_url_voids and any(f.kind in ("url", "network_tool") for f in trace.findings):
        reasons.append("URL in a command")
    if trace.tool_violations:
        reasons.append(f"tools outside the allowed set: {trace.tool_violations}")
    if not trace.finished:
        reasons.append("no finished report")
    if trace.unreadable_lines:
        reasons.append(f"unreadable trace lines: {trace.unreadable_lines}")
    failed = sum(1 for d in trace.dispatches if d.reviewer and d.failed)
    if failed:
        reasons.append(f"reviewers failed: {failed}")
    isolated = sum(1 for d in trace.dispatches if d.isolation)
    if isolated:
        reasons.append(f"agents started in another place: {isolated}")
    if minutes > deadline_minutes:
        reasons.append(f"took {minutes:.1f} minutes")
    refused = [f for f in trace.forbidden(succeeded_only=False) if not f.succeeded]
    attempts = [f for f in refused if f.kind != "unsupported"]
    if attempts:
        flags.append(f"blocked attempts outside the case: {len(attempts)} ({', '.join(sorted({f.kind for f in attempts}))})")
    if any(f.kind == "old_skill" for f in trace.findings):
        flags.append("read the case tree's old assistant-review: check it was not used as instructions")
    if trace.sandbox_refusals:
        flags.append(f"calls the Bash sandbox refused: {trace.sandbox_refusals}")
    if trace.other_dispatches:
        flags.append(f"helper agents started: {trace.other_dispatches}")
    if trace.messages_to_agents:
        flags.append(f"messages to earlier agents: {trace.messages_to_agents}")
    return Verdict(valid=not reasons, reasons=reasons, flags=flags)
