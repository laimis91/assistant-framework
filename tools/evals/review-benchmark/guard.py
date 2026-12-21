"""Run-time guard for review-benchmark runs, and the same rules for the trace reader.

As a PreToolUse hook (python3 -I guard.py <policy.json>) it reads the hook input on stdin and refuses any tool call
that reaches outside the case. It fails closed: a call it cannot parse is refused. Bash may only run one plain
read-only git command, with no shell syntax, no global git options and no option that reads, writes or runs
something outside the case. Read, Grep and Glob may only reach the case copy, the pinned skill copy and the run's own
output folders; Edit and Write only the case copy outside .git, and only when the policy allows edits.

This file imports nothing from the benchmark: the hook runs in isolated mode from the case folder.
"""
import fnmatch
import json
import os
import re
import shlex
import sys
from dataclasses import dataclass

MARKER = "[benchmark guard]"
ALLOWED_GIT = ("diff", "show", "log", "grep", "blame", "status", "ls-files", "rev-parse")
GLOBAL_OK = ("--no-pager", "-P")
# Long options that read or write outside the case, run a command or pick another repository. Git accepts any unique
# prefix of a long option, so every prefix of these is refused too.
DANGEROUS_LONG = ("no-index", "output", "output-directory", "git-dir", "work-tree", "exec-path", "ext-diff", "textconv",
                  "open-files-in-pager", "file", "contents", "ignore-revs-file", "pathspec-from-file", "exclude-from",
                  "exclude-per-directory", "orderfile", "namespace", "super-prefix", "resolve-git-dir", "config-env",
                  "upload-pack", "attr-source", "index-file", "object-directory", "alternate-refs", "pager")
# Short options per subcommand: ones that read a file or run a command, and ones whose value is attached, after
# which the rest of the cluster is that value.
DANGEROUS_SHORT = {"grep": set("Of"), "blame": set("S"), "ls-files": set("X"), "diff": set("O"), "log": set("O"),
                   "show": set("O")}
VALUE_SHORT = {"grep": set("eABCm"), "blame": set("LCM"), "ls-files": set("x"), "diff": set("nUSGlLMCBX"),
               "log": set("nUSGlLMCBX"), "show": set("nUSGlLMCBX")}
# Long options whose value may follow as the next word; that word is a value, not a path.
VALUE_LONG = ("grep", "author", "committer", "since", "until", "after", "before", "max-count", "skip", "date",
              "encoding", "max-depth", "threads", "abbrev", "min-parents", "max-parents", "word-diff-regex")
# Redirects that only discard or merge output.
HARMLESS_REDIRECT = re.compile(r"\s+(?:[12]?>|&>)\s*/dev/null\b|\s+2>&1\b")
SCRIPT_CHARS = set("^$*?[](){},|\\+")
PUNCTUATION = ";&|<>()"
SEPARATORS = ("&&", "||", ";")
URL = re.compile(r"[a-z][a-z0-9+.-]*://", re.IGNORECASE)
EDIT_TOOLS = ("Edit", "Write", "NotebookEdit", "MultiEdit")


@dataclass
class Decision:
    allowed: bool
    kind: str = ""      # outside, escape, unsupported, url
    reason: str = ""


ALLOW = Decision(True)


def refuse(kind, reason):
    return Decision(False, kind, reason)


def normalize(path):
    return os.path.normpath(os.path.realpath(os.path.expanduser(path)))


def inside(path, root):
    path, root = normalize(path), normalize(root)
    return path == root or path.startswith(root.rstrip("/") + "/")


class Policy:
    """Where one run may read and write. own_roots are glob patterns; {session} is replaced by the session id."""

    def __init__(self, workspace, plugin_dir, config_dir, uid, allow_edit=False, temp_dirs=("/private/tmp",)):
        self.workspace = normalize(workspace)
        self.plugin_dir = normalize(plugin_dir)
        self.config_dir = normalize(config_dir)
        self.uid = uid
        self.allow_edit = allow_edit
        self.temp_dirs = tuple(normalize(t) for t in temp_dirs)

    @classmethod
    def load(cls, path):
        with open(path) as handle:
            data = json.load(handle)
        return cls(data["workspace"], data["plugin_dir"], data["config_dir"], data["uid"], data.get("allow_edit", False),
                   tuple(data.get("temp_dirs", ("/private/tmp",))))

    def as_dict(self):
        return {"workspace": self.workspace, "plugin_dir": self.plugin_dir, "config_dir": self.config_dir,
                "uid": self.uid, "allow_edit": self.allow_edit, "temp_dirs": list(self.temp_dirs)}

    def own_root(self, path, sessions):
        """True for the run's own background task output or persisted tool results."""
        path = normalize(path)
        for session in sessions:
            if not session:
                continue
            patterns = [f"{temp}/claude-{self.uid}/*/{session}" for temp in self.temp_dirs]
            patterns.append(f"{self.config_dir}/projects/*/{session}")
            for pattern in patterns:
                for depth in range(len(path.split("/")), 0, -1):
                    prefix = "/".join(path.split("/")[:depth])
                    if fnmatch.fnmatchcase(prefix, pattern):
                        return True
        return False

    def readable(self, path, sessions):
        return inside(path, self.workspace) or inside(path, self.plugin_dir) or self.own_root(path, sessions)

    def writable(self, path):
        if not self.allow_edit or not inside(path, self.workspace):
            return False
        relative = os.path.relpath(normalize(path), self.workspace)
        return ".git" not in relative.split(os.sep)


def resolve(token, cwd):
    return normalize(token if token.startswith(("/", "~")) else os.path.join(cwd, token))


def looks_like_path(token):
    return token.startswith(("/", "~")) or ".." in token.split("/")


def tokens_of(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=PUNCTUATION)
    lexer.whitespace_split = True
    return list(lexer)


def expands(command):
    """True when the shell would expand or substitute something: $ or a backtick outside single quotes, or a line
    break anywhere."""
    if "\n" in command or "\r" in command:
        return True
    quote = ""
    escaped = False
    for char in command:
        if escaped:
            escaped = False
            continue
        if char == "\\" and quote != "'":
            escaped = True
            continue
        if quote == "'":
            if char == "'":
                quote = ""
            continue
        if char in "$`":
            return True
        if char == '"':
            quote = "" if quote == '"' else '"'
        elif char == "'" and not quote:
            quote = "'"
    return False


def check_bash(command, cwd, policy, sessions=()):
    """Allow one plain read-only git command inside the case. Everything else is refused with a kind."""
    if not inside(cwd, policy.workspace):
        return refuse("outside", f"the working folder {cwd} is outside the case")
    if URL.search(command):
        return refuse("url", "commands may not name a URL")
    if expands(command):
        return refuse("escape", "no shell expansion, substitution or line breaks")
    try:
        tokens = tokens_of(HARMLESS_REDIRECT.sub(" ", command))
    except ValueError:
        return refuse("unsupported", "the command could not be parsed")
    if not tokens:
        return refuse("unsupported", "empty command")
    # Plain git commands may be chained with &&, || or ; and each part is checked; pipes, redirects, background jobs
    # and subshells are refused.
    segments, current = [], []
    for token in tokens:
        if token in SEPARATORS:
            segments.append(current)
            current = []
        elif set(token) <= set(PUNCTUATION):
            return refuse("unsupported", "no pipes, redirects, background jobs or subshells")
        else:
            current.append(token)
    segments.append(current)
    for segment in segments:
        decision = check_git(segment, cwd, policy, sessions)
        if not decision.allowed:
            return decision
    return ALLOW


def outside_path(tokens, cwd, policy, sessions):
    """The first word that names a path the run may not read; words that look like a sed or grep script are skipped."""
    for token in tokens:
        if token.startswith(("/", "~")) and not set(token) & SCRIPT_CHARS:
            if not policy.readable(resolve(token, cwd), sessions):
                return token
    return None


def check_git(tokens, cwd, policy, sessions=()):
    if not tokens:
        return refuse("unsupported", "empty command in a list")
    first = tokens[0]
    if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", first):
        kind = "escape" if first.upper().startswith(("GIT_", "HOME=", "PATH=")) else "unsupported"
        return refuse(kind, "no environment assignments")
    if first == "cd" or first == "pushd":
        target = tokens[1] if len(tokens) > 1 else "~"
        kind = "outside" if not policy.readable(resolve(target, cwd), sessions) else "unsupported"
        return refuse(kind, "do not change folder; run git from the case folder")
    if first != "git":
        if outside_path(tokens[1:], cwd, policy, sessions):
            return refuse("outside", "this names a path outside the case; only read-only git commands may run")
        return refuse("unsupported", "only read-only git commands may run: " + ", ".join(ALLOWED_GIT))
    index = 1
    while index < len(tokens) and tokens[index].startswith("-"):
        if tokens[index] == "-C" and index + 1 < len(tokens):
            if not inside(resolve(tokens[index + 1], cwd), policy.workspace):
                return refuse("outside", f"git -C {tokens[index + 1]} is outside the case")
            index += 2
            continue
        if tokens[index] not in GLOBAL_OK:
            return refuse("escape", f"git option {tokens[index]} is not allowed before the subcommand")
        index += 1
    if index >= len(tokens):
        return refuse("unsupported", "git needs a subcommand")
    sub = tokens[index]
    if sub not in ALLOWED_GIT:
        return refuse("unsupported", f"git {sub} is not allowed; use one of " + ", ".join(ALLOWED_GIT))
    paths_only, skip_value = False, False
    # git grep takes its pattern as the first word unless -e or -f gives it.
    pattern_pending = sub == "grep" and not any(t in ("-e", "-f") or t.startswith(("-e", "--regexp")) for t in tokens[index + 1:])
    for token in tokens[index + 1:]:
        if skip_value:
            skip_value = False
            continue
        if token.startswith("~"):
            return refuse("outside", f"{token} is outside the case")
        if not paths_only and pattern_pending and not token.startswith("-"):
            pattern_pending = False
            continue
        if paths_only or not token.startswith("-") or token == "-":
            # rev:path names a file inside the repository's own objects, so only plain paths are checked.
            tree_path = ":" in token and not token.startswith("/")
            if not tree_path and looks_like_path(token) and not inside(resolve(token, cwd), policy.workspace):
                return refuse("outside", f"{token} is outside the case")
            continue
        if token == "--":
            paths_only = True
            continue
        if token.startswith("--"):
            name, _, value = token[2:].partition("=")
            name = name.lower()
            if name and any(option.startswith(name) for option in DANGEROUS_LONG):
                return refuse("escape", f"git option --{name} is not allowed")
            if value and looks_like_path(value) and not inside(resolve(value, cwd), policy.workspace):
                return refuse("outside", f"{value} is outside the case")
            skip_value = not value and name in VALUE_LONG
            continue
        cluster = token[1:]
        if cluster.isdigit():
            continue
        for position, letter in enumerate(cluster):
            if letter in DANGEROUS_SHORT.get(sub, set()):
                return refuse("escape", f"git {sub} -{letter} is not allowed")
            if letter in VALUE_SHORT.get(sub, set()):
                # A value-taking letter last in the cluster takes the next word as its value.
                skip_value = position == len(cluster) - 1 and not (letter in "MCBX" and sub != "grep")
                break
    return ALLOW


def literal_prefix(pattern):
    match = re.search(r"[*?\[{]", pattern)
    prefix = pattern[:match.start()] if match else pattern
    return prefix.rsplit("/", 1)[0] if match and "/" in prefix else (prefix or ".")


def check(tool, data, cwd, policy, sessions=()):
    """Decide one tool call. Tools the guard does not know pass; the run's tool list already limits them."""
    data = data or {}
    sessions = tuple(sessions)
    if tool == "Bash":
        return check_bash(str(data.get("command", "")), cwd, policy, sessions)
    if tool == "Read":
        path = resolve(str(data.get("file_path", "")), cwd)
        return ALLOW if policy.readable(path, sessions) else refuse("outside", f"{path} is outside the case")
    if tool in ("Grep", "Glob"):
        base = resolve(str(data.get("path") or cwd), cwd)
        if not policy.readable(base, sessions):
            return refuse("outside", f"{base} is outside the case")
        pattern = str(data.get("pattern") or "") if tool == "Glob" else ""
        if pattern and looks_like_path(pattern):
            target = resolve(literal_prefix(pattern), base)
            if not policy.readable(target, sessions):
                return refuse("outside", f"{pattern} reaches outside the case")
        return ALLOW
    if tool in EDIT_TOOLS:
        path = resolve(str(data.get("file_path") or data.get("notebook_path") or ""), cwd)
        return ALLOW if policy.writable(path) else refuse("outside", f"edits are allowed only in the case copy, not {path}")
    if tool in ("Agent", "Task") and data.get("isolation"):
        return refuse("escape", "agents must run in this case folder")
    if tool in ("WebFetch", "WebSearch"):
        return refuse("url", "no network access")
    return ALLOW


def main(argv):
    try:
        policy = Policy.load(argv[1])
        event = json.load(sys.stdin)
        sessions = [event.get("session_id", "")]
        decision = check(event.get("tool_name", ""), event.get("tool_input") or {}, event.get("cwd") or policy.workspace,
                         policy, sessions)
    except Exception as error:  # Fail closed: a guard that cannot decide refuses.
        decision = refuse("unsupported", f"guard error: {type(error).__name__}")
    if decision.allowed:
        return 0
    json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                      "permissionDecisionReason": f"{MARKER} {decision.kind}: {decision.reason}"}}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
