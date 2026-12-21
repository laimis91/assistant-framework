#!/usr/bin/env python3
"""Build the benchmark's case repositories and the pinned skill copy. No model calls.

Each case becomes a new repository with exactly two commits: `base` on branch `main` and
`change` on branch `change`. Both trees are the head tree without `plugins/` and `.claude/`;
the base tree has the slice's files (every changed file for a whole change) put back to their
old version. No clone, no remote, no later commits.

Usage:
  build_cases.py cases   [--set tuning|heldout] [--force]   build the repositories and check them
  build_cases.py plugin                                    build the one-skill plugin copy
  build_cases.py terms   [--set tuning|heldout]             search the skill copy for answer terms
  build_cases.py fingerprint                               write heldout.sha256 from the local file

Held-out output is printed only as totals.
"""
import argparse
import io
import os
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402

NEUTRAL_IDENTITY = {"GIT_AUTHOR_NAME": "author", "GIT_AUTHOR_EMAIL": "author@example.invalid",
                    "GIT_COMMITTER_NAME": "author", "GIT_COMMITTER_EMAIL": "author@example.invalid",
                    "GIT_AUTHOR_DATE": "2026-01-01T12:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T12:00:00Z"}


class Git:
    """Runs git in one repository with no user or system configuration."""

    def __init__(self, cwd):
        self.cwd = Path(cwd)

    def environment(self, extra=None):
        environment = common.base_environment(os.environ)
        environment.update(extra or {})
        return environment

    def run(self, *args, extra=None, data=None):
        # No hooks, no signing and no ignore files: the XDG excludes file still applies when global config is off.
        completed = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
                                    "-c", "core.excludesFile=/dev/null", *args],
                                   cwd=self.cwd, env=self.environment(extra), input=data, capture_output=True)
        if completed.returncode:
            raise RuntimeError(f"git {' '.join(args[:3])} failed: {completed.stderr.decode(errors='replace')[:300]}")
        return completed.stdout

    def text(self, *args):
        return self.run(*args).decode()


def changed_files(source, base, head):
    """Return [(path, added, removed)] between two commits, without dropped folders. Binary counts as 0."""
    rows = []
    out = source.text("diff", "--numstat", "--no-renames", base, head)
    for line in out.splitlines():
        added, removed, path = line.split("\t", 2)
        if common.dropped(path):
            continue
        rows.append((path, 0 if added == "-" else int(added), 0 if removed == "-" else int(removed)))
    return rows


def tree_entries(source, commit):
    """Return {path: (mode, object)} for a commit's files, without dropped folders."""
    entries = {}
    for line in source.text("ls-tree", "-r", "-z", "--full-tree", commit).split("\0"):
        if not line:
            continue
        meta, path = line.split("\t", 1)
        mode, kind, obj = meta.split()
        if kind != "blob" or common.dropped(path):
            continue
        entries[path] = (mode, obj)
    return entries


def extract_head(source, head, dest):
    """Write the head tree from git archive, then check it holds exactly the expected files."""
    archive = source.run("archive", "--format=tar", head)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        members = [m for m in tar.getmembers() if not common.dropped(m.name.rstrip("/") + ("/x" if m.isdir() else ""))]
        tar.extractall(dest, members=members, filter="tar")
    expected = set(tree_entries(source, head))
    found = {str(p.relative_to(dest)) for p in Path(dest).rglob("*") if p.is_file() or p.is_symlink()}
    if found != expected:
        raise RuntimeError(f"archive of {head[:12]} differs from its tree: {len(found ^ expected)} paths")


def write_version(source, commit, path, dest, entries):
    target = Path(dest) / path
    if path not in entries:
        if target.exists() or target.is_symlink():
            target.unlink()
        return
    mode, obj = entries[path]
    content = source.run("cat-file", "blob", obj)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() or target.is_symlink():
        target.unlink()
    if mode == "120000":
        os.symlink(content.decode(), target)
        return
    target.write_bytes(content)
    os.chmod(target, 0o755 if mode == "100755" else 0o644)


def prune_empty_dirs(root):
    for directory in sorted((p for p in Path(root).rglob("*") if p.is_dir() and ".git" not in p.parts), reverse=True):
        if not any(directory.iterdir()):
            directory.rmdir()


def slice_files(case, source):
    rows = changed_files(source, case["base"], case["head"])
    return [row for row in rows if common.in_slice(row[0], case.get("slice"))]


def build_case(case, source, parent):
    """Build one case repository under parent/<random id>. Return the folder."""
    files = slice_files(case, source)
    folder = Path(parent) / secrets.token_hex(6)
    folder.mkdir(parents=True)
    extract_head(source, case["head"], folder)
    base_entries = tree_entries(source, case["base"])
    head_entries = tree_entries(source, case["head"])
    for path, _, _ in files:
        write_version(source, case["base"], path, folder, base_entries)
    prune_empty_dirs(folder)
    repo = Git(folder)
    repo.run("init", "-q", "-b", "main")
    repo.run("add", "-A", "--force")
    repo.run("commit", "-q", "--allow-empty", "-m", "base", extra=NEUTRAL_IDENTITY)
    repo.run("switch", "-q", "-c", "change")
    for path, _, _ in files:
        write_version(source, case["head"], path, folder, head_entries)
    prune_empty_dirs(folder)
    repo.run("add", "-A", "--force")
    repo.run("commit", "-q", "-m", "change", extra=NEUTRAL_IDENTITY)
    repo.run("gc", "-q", "--prune=now")
    return folder


def answer_terms(cases):
    return sorted({term.lower() for case in cases for term in case.get("answer_terms", [])}, key=len, reverse=True)


def expected_trees(case, source):
    """Return the expected {path: (mode, object)} of the case's main and change commits."""
    head = tree_entries(source, case["head"])
    base = tree_entries(source, case["base"])
    main = dict(head)
    for path, _, _ in slice_files(case, source):
        if path in base:
            main[path] = base[path]
        else:
            main.pop(path, None)
    return main, head


def check_case(folder, case, terms=(), source=None):
    """Return a list of problems with a built case. Empty means it passes every builder check.
    With the source repository, both commits are also compared file by file with the expected trees."""
    problems = []
    repo = Git(folder)
    if source is not None:
        for ref, expected in zip(("main", "change"), expected_trees(case, source)):
            if tree_entries(repo, ref) != expected:
                problems.append(f"{ref} differs from the expected tree")
    if repo.text("rev-list", "--all", "--count").strip() != "2":
        problems.append("history is not exactly two commits")
    if repo.text("remote").strip():
        problems.append("has a remote")
    branches = set(repo.text("for-each-ref", "--format=%(refname:short)", "refs/heads").split())
    if branches != {"main", "change"}:
        problems.append(f"branches are {sorted(branches)}")
    if repo.text("rev-parse", "--abbrev-ref", "HEAD").strip() != "change":
        problems.append("HEAD is not on change")
    if repo.text("log", "--format=%s", "--all").split() != ["change", "base"]:
        problems.append("commit messages are not neutral")
    numstat = [line.split("\t") for line in repo.text("diff", "--numstat", "main", "change").splitlines()]
    files, added, removed = len(numstat), sum(int(a) for a, _, _ in numstat if a != "-"), sum(int(r) for _, r, _ in numstat if r != "-")
    expected = case["expected_diff"]
    if (files, added, removed) != (expected["files"], expected["added"], expected["removed"]):
        problems.append(f"diff is {files} files +{added} -{removed}, expected {expected['files']} +{expected['added']} -{expected['removed']}")
    band = common.SIZE_BAND
    if not band["min_files"] <= files <= band["max_files"] or added + removed > band["max_lines"]:
        problems.append("diff is outside the medium size band")
    for ref in ("main", "change"):
        names = repo.text("ls-tree", "-r", "--name-only", ref).splitlines()
        if any(name.split("/")[0] in common.DROPPED_DIRS or ".claude" in name.split("/")[:-1] for name in names):
            problems.append(f"{ref} has an agent settings folder or plugins copy")
        if any(Path(name).name in common.FORBIDDEN_FILES for name in names):
            problems.append(f"{ref} has an MCP configuration")
    visible = " ".join([Path(folder).name, *branches, "base", "change"]).lower()
    if any(term in visible for term in terms):
        problems.append("an answer term appears in a folder, branch or commit name")
    return problems


def build_set(name, force=False):
    data = common.load_cases(common.CASES_FILE if name == "tuning" else common.HELDOUT_FILE)
    cases = data["cases"]
    parent = common.CASES_DIR if name == "tuning" else common.ANSWERS_DIR / "cases"
    index_file = parent / "index.json"
    index = common.load_json(index_file) if index_file.exists() else {}
    if force:
        for old in index.values():
            shutil.rmtree(old, ignore_errors=True)
        index = {}
    source = Git(common.REPO)
    terms = answer_terms(cases)
    failures = 0
    log = []
    for case in cases:
        folder = index.get(case["id"])
        if folder is None or not Path(folder).exists():
            case["head"] = source.text("rev-parse", case["head"]).strip()
            case["base"] = source.text("rev-parse", case["base"]).strip()
            folder = str(build_case(case, source, parent))
            index[case["id"]] = folder
        problems = check_case(folder, case, terms, source)
        failures += bool(problems)
        log.append(f"{case['id']}: {'ok' if not problems else '; '.join(problems)}")
    common.write_json(index_file, index)
    if name == "tuning":
        print("\n".join(log))
    else:
        # Held-out details stay in the answers folder; only totals are printed.
        (parent / "build-log.txt").write_text("\n".join(log) + "\n")
    print(f"{name}: {len(cases) - failures} of {len(cases)} cases pass the builder checks")
    return failures


def build_plugin(commit):
    """Copy only assistant-review and the Claude plugin manifest from the pinned commit."""
    source = Git(common.REPO)
    full = source.text("rev-parse", commit).strip()
    dest = common.WORKSPACES / f"plugin-{full[:8]}"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    prefix = "plugins/assistant-framework/"
    archive = source.run("archive", "--format=tar", full, prefix + ".claude-plugin/plugin.json", prefix + "skills/assistant-review")
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(dest, filter="tar")
    inner = dest / "plugins" / "assistant-framework"
    for child in inner.iterdir():
        shutil.move(str(child), dest / child.name)
    shutil.rmtree(dest / "plugins")
    shutil.rmtree(dest / "skills" / "assistant-review" / "evals", ignore_errors=True)
    skills = sorted(p.name for p in (dest / "skills").iterdir())
    if skills != ["assistant-review"]:
        raise RuntimeError(f"plugin copy holds {skills}")
    return dest


def term_pattern(term):
    """A word boundary only at ends of the term that are word characters, so "< <(" still matches "done < <(ruby"."""
    start = r"(?<![\w-])" if re.match(r"[\w-]", term[0]) else ""
    end = r"(?![\w-])" if re.match(r"[\w-]", term[-1]) else ""
    return start + re.escape(term) + end


def search_terms(plugin_dir, cases):
    """Return {case id: [(term, file, line number)]} for answer terms found in the skill copy."""
    hits = {}
    files = [p for p in Path(plugin_dir).rglob("*") if p.is_file()] if Path(plugin_dir).is_dir() else []
    if not files:
        raise RuntimeError(f"no skill copy at {plugin_dir}; run the plugin command first")
    for case in cases:
        for term in case.get("answer_terms", []):
            pattern = re.compile(term_pattern(term), re.IGNORECASE)
            for path in files:
                for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
                    if pattern.search(line):
                        hits.setdefault(case["id"], []).append((term, str(path.relative_to(plugin_dir)), number))
    return hits


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["cases", "plugin", "terms", "fingerprint"])
    parser.add_argument("--set", default="tuning", choices=["tuning", "heldout"])
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.command == "cases":
        return 1 if build_set(args.set, args.force) else 0
    if args.command == "plugin":
        commit = common.load_cases()["skill"]["commit"]
        print(build_plugin(commit))
        return 0
    if args.command == "terms":
        commit = common.load_cases()["skill"]["commit"]
        plugin_dir = common.WORKSPACES / f"plugin-{commit[:8]}"
        cases = common.load_cases(common.CASES_FILE if args.set == "tuning" else common.HELDOUT_FILE)["cases"]
        hits = search_terms(plugin_dir, cases)
        if args.set == "tuning":
            for case_id, rows in sorted(hits.items()):
                for term, path, number in rows:
                    print(f"{case_id}: '{term}' in {path}:{number}")
        print(f"{args.set}: {sum(len(r) for r in hits.values())} answer-term hits in {len(hits)} cases")
        return 0
    common.HELDOUT_HASH_FILE.write_text(f"{common.sha256_file(common.HELDOUT_FILE)}  heldout.json\n")
    print(f"wrote {common.HELDOUT_HASH_FILE.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
