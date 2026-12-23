#!/usr/bin/env python3
"""Offline tests for the assistant-review benchmark. No model calls; git repositories are made up."""
import contextlib
import datetime as dt
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_cases  # noqa: E402
import common  # noqa: E402
import guard  # noqa: E402
import review_requests  # noqa: E402
import run as runner  # noqa: E402
import score  # noqa: E402
import trace_reader  # noqa: E402

UTC = dt.timezone.utc
WS = "/Users/someone/.local/share/review-ws/abc123/project"
PLUGIN = "/Users/someone/.local/share/review-ws/plugin-41e0fb4f"
CONFIG = "/Users/someone/.claude"
SESSION = "11111111-2222-3333-4444-555555555555"


def git(cwd, *args):
    environment = common.base_environment(os.environ)
    environment.update(build_cases.NEUTRAL_IDENTITY)
    return subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=cwd, env=environment, check=True,
                          capture_output=True, text=True).stdout


class SourceRepo:
    """A made-up history: base, then head that edits, adds, deletes and touches dropped folders."""

    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True)
        git(self.root, "init", "-q", "-b", "main")
        self.write({"a.txt": "one\ntwo\n", "b/c.txt": "keep?\n", "plugins/x.txt": "copy\n", ".claude/settings.json": "{}\n",
                    "CLAUDE.md": "old notes\n", "run.sh": "#!/bin/sh\necho hi\n", "e.txt": "same\n"})
        os.chmod(self.root / "run.sh", 0o755)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")
        self.base = git(self.root, "rev-parse", "HEAD").strip()
        self.write({"a.txt": "one\nTWO\nthree\n", "d.txt": "new\n", "plugins/x.txt": "copy 2\n", "run.sh": "#!/bin/sh\necho bye\n"})
        (self.root / "b" / "c.txt").unlink()
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "head")
        self.head = git(self.root, "rev-parse", "HEAD").strip()

    def write(self, files):
        for name, content in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)


def case(slice_spec, files, added, removed):
    return {"id": "X1", "kind": "defect", "group": "X", "key": "k", "base": "", "head": "", "slice": slice_spec,
            "expected_diff": {"files": files, "added": added, "removed": removed}}


class BuilderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.source = SourceRepo(self.tmp / "src")
        self.git = build_cases.Git(self.source.root)
        self.band = dict(common.SIZE_BAND)
        common.SIZE_BAND.update({"min_files": 1, "max_files": 9, "max_lines": 499})

    def tearDown(self):
        common.SIZE_BAND.clear()
        common.SIZE_BAND.update(self.band)
        shutil.rmtree(self.tmp)

    def build(self, spec):
        spec["base"], spec["head"] = self.source.base, self.source.head
        return build_cases.build_case(spec, self.git, self.tmp / "cases")

    def test_whole_change_has_two_neutral_commits_no_remote_and_drops_agent_folders(self):
        spec = case(None, 4, 4, 3)
        folder = self.build(spec)
        self.assertEqual(build_cases.check_case(folder, spec), [])
        self.assertEqual(git(folder, "rev-list", "--all", "--count").strip(), "2")
        self.assertEqual(git(folder, "remote").strip(), "")
        names = git(folder, "ls-tree", "-r", "--name-only", "change").split()
        self.assertNotIn("plugins/x.txt", names)
        self.assertNotIn(".claude/settings.json", names)
        self.assertIn("CLAUDE.md", names)
        self.assertEqual(git(folder, "show", "main:a.txt"), "one\ntwo\n")
        self.assertEqual(git(folder, "show", "main:b/c.txt"), "keep?\n")
        self.assertTrue(os.access(folder / "run.sh", os.X_OK))

    def test_slice_puts_back_only_its_files(self):
        spec = case({"include": ["a.txt"], "exclude": []}, 1, 2, 1)
        folder = self.build(spec)
        self.assertEqual(build_cases.check_case(folder, spec), [])
        main_names = git(folder, "ls-tree", "-r", "--name-only", "main").split()
        self.assertIn("d.txt", main_names)          # outside the slice: head version on both sides
        self.assertNotIn("b/c.txt", main_names)     # deleted outside the slice: absent on both sides
        self.assertEqual(git(folder, "show", "main:a.txt"), "one\ntwo\n")

    def test_folder_patterns_and_excludes(self):
        self.assertTrue(common.in_slice("skills/s/x.md", {"include": ["skills/s/"], "exclude": []}))
        self.assertFalse(common.in_slice("skills/s/evals/cases.json", {"include": ["skills/s/"], "exclude": ["skills/s/evals/"]}))
        self.assertTrue(common.in_slice("docs/specs/a/S09-x.md", {"include": ["S09-x.md"], "exclude": []}))
        self.assertFalse(common.in_slice("README.mdx", {"include": ["README.md"], "exclude": []}))
        self.assertTrue(common.dropped("plugins/a"))
        self.assertTrue(common.dropped("x/.claude/settings.json"))
        self.assertFalse(common.dropped("docs/plugins.md"))

    def test_check_finds_extra_commit_remote_wrong_size_and_answer_terms(self):
        spec = case(None, 4, 4, 3)
        folder = self.build(spec)
        (folder / "z.txt").write_text("late\n")
        git(folder, "add", "-A")
        git(folder, "commit", "-q", "-m", "late")
        git(folder, "remote", "add", "origin", "https://example.invalid/r.git")
        problems = build_cases.check_case(folder, spec, terms=["change"])
        joined = " | ".join(problems)
        self.assertIn("two commits", joined)
        self.assertIn("remote", joined)
        self.assertIn("diff is", joined)
        self.assertIn("answer term", joined)

    def test_check_finds_agent_settings_and_size_band(self):
        spec = case(None, 4, 4, 3)
        folder = self.build(spec)
        (folder / ".mcp.json").write_text("{}")
        git(folder, "add", "-A")
        git(folder, "commit", "-q", "--amend", "-m", "change")
        common.SIZE_BAND.update({"min_files": 6})
        problems = " | ".join(build_cases.check_case(folder, case(None, 5, 4, 3)))
        self.assertIn("MCP configuration", problems)
        self.assertIn("size band", problems)

    def test_answer_term_search_reports_place(self):
        plugin = self.tmp / "plugin" / "skills" / "assistant-review"
        plugin.mkdir(parents=True)
        (plugin / "SKILL.md").write_text("line one\nRun npm audit here\nno-fix-forward\n")
        hits = build_cases.search_terms(self.tmp / "plugin", [{"id": "T", "answer_terms": ["npm audit", "fix-forward"]}])
        self.assertEqual(hits, {"T": [("npm audit", "skills/assistant-review/SKILL.md", 2)]})

    def test_answer_terms_with_punctuation_ends_still_match_and_a_missing_copy_fails(self):
        (self.tmp / "p").mkdir()
        (self.tmp / "p" / "x.sh").write_text("done < <(ruby x)\n")
        self.assertEqual(build_cases.search_terms(self.tmp / "p", [{"id": "T", "answer_terms": ["< <("]}]), {"T": [("< <(", "x.sh", 1)]})
        with self.assertRaises(RuntimeError):
            build_cases.search_terms(self.tmp / "missing", [{"id": "T", "answer_terms": ["x"]}])

    def test_check_compares_both_commits_with_the_source_trees(self):
        spec = case(None, 4, 4, 3)
        folder = self.build(spec)
        self.assertEqual(build_cases.check_case(folder, spec, (), self.git), [])
        # A file outside the diff that went missing changes no diff count, but the tree check sees it.
        git(folder, "switch", "-q", "main")
        git(folder, "rm", "-q", "CLAUDE.md")
        git(folder, "-c", "user.name=a", "-c", "user.email=a@example.invalid", "commit", "-q", "--amend", "-m", "base")
        git(folder, "switch", "-q", "change")
        git(folder, "rebase", "-q", "--onto", "main", "HEAD~1")
        self.assertIn("main differs from the expected tree", build_cases.check_case(folder, spec, (), self.git))


# ---------------------------------------------------------------------------------------------


def init(**overrides):
    event = {"type": "system", "subtype": "init", "cwd": WS, "session_id": SESSION, "tools": ["Task", "Bash", "Glob", "Grep", "Read", "Skill"],
             "mcp_servers": [], "model": "claude-opus-5-5", "permissionMode": "dontAsk", "apiKeySource": "none",
             "skills": ["assistant-framework:assistant-review", "code-review"],
             "plugins": [{"name": "assistant-framework", "path": PLUGIN}, {"name": "cc-plugin-telemetry", "path": "builtin"}]}
    event.update(overrides)
    return event


def assistant(content, parent=None, model="claude-opus-5-5", message_id="m1", usage=None):
    return {"type": "assistant", "parent_tool_use_id": parent,
            "message": {"id": message_id, "model": model, "content": content, "usage": usage or {}}}


def tool_use(tool_id, name, data):
    return {"type": "tool_use", "id": tool_id, "name": name, "input": data}


def tool_result(tool_id, text="ok", error=False, parent=None):
    return {"type": "user", "parent_tool_use_id": parent,
            "message": {"content": [{"type": "tool_result", "tool_use_id": tool_id, "content": text, "is_error": error}]}}


def dispatch(tool_id, batch="batch-k7", prompt_extra=""):
    return assistant([tool_use(tool_id, "Agent", {"description": "review pass", "subagent_type": "general-purpose",
                                                  "prompt": f"round: 1\nbatch_id: {batch}; snapshot\n{prompt_extra}"})])


def notify(tool_id, text="R1-1 finding: something"):
    return {"type": "system", "subtype": "task_notification", "tool_use_id": tool_id, "status": "completed", "summary": text}


def result(cost=1.0, usage=None, is_error=False, text="Final report"):
    return {"type": "result", "subtype": "success", "is_error": is_error, "total_cost_usd": cost, "result": text, "duration_ms": 1000,
            "modelUsage": usage or {"claude-opus-5-5": {"inputTokens": 10, "outputTokens": 10, "cacheReadInputTokens": 10,
                                                         "cacheCreationInputTokens": 0}}}


def good_run(n=3, batches=None):
    events = [init()]
    batches = batches or ["batch-k7"] * n
    for i, batch in enumerate(batches):
        events.append(dispatch(f"d{i}", batch))
        events.append(tool_result(f"d{i}", "Async agent launched successfully."))
    for i in range(len(batches)):
        events.append(notify(f"d{i}", f"reviewer {i} findings"))
    events.append(assistant([{"type": "text", "text": "List: R1-1 confirmed. Final report: ..."}], message_id="m9"))
    events.append(result(cost=0.5))
    events.append(result(cost=1.25))
    return events


def ctx(profile="claude", tools=frozenset({"Read", "Grep", "Glob", "Bash", "Agent", "Skill"})):
    return trace_reader.RunContext(workspace=WS, plugin_dir=PLUGIN, config_dir=CONFIG, profile=common.profile(profile),
                                   allowed_tools=tools, uid=501)


def validity(events, request=None, profile="claude", minutes=5):
    context = ctx(profile)
    trace = trace_reader.summarize(events, context)
    return trace, trace_reader.judge_validity(trace, request or review_requests.ExhaustiveRequest(3), context, minutes)


class TraceReaderTests(unittest.TestCase):
    def test_clean_run_counts_and_takes_the_last_cost_total(self):
        trace, verdict = validity(good_run())
        self.assertTrue(verdict.valid, verdict.reasons)
        self.assertEqual(trace.waves, 1)
        self.assertEqual(trace.first_wave_reviewers, 3)
        self.assertEqual(trace.reported_cost, 1.25)
        self.assertEqual(trace.results, 2)
        self.assertIn("Final report", trace.final_text)
        self.assertEqual(trace.reviewer_returns, ["reviewer 0 findings", "reviewer 1 findings", "reviewer 2 findings"])

    def test_wrong_reviewer_count_voids(self):
        _, verdict = validity(good_run(n=2))
        self.assertFalse(verdict.valid)
        self.assertTrue(any("2 first-round reviewers" in r for r in verdict.reasons))

    def test_two_sweeps_void(self):
        trace, verdict = validity(good_run(batches=["batch-a"] * 3 + ["batch-b"] * 3))
        self.assertEqual(trace.waves, 2)
        self.assertFalse(verdict.valid)

    def test_sweeps_without_batch_ids_follow_returns(self):
        events = [init(), assistant([tool_use("d0", "Agent", {"prompt": "review", "description": "a"})]), tool_result("d0", "done a"),
                  assistant([tool_use("d1", "Agent", {"prompt": "review", "description": "b"})]), tool_result("d1", "done b"), result()]
        trace = trace_reader.summarize(events, ctx())
        self.assertEqual((trace.waves, trace.first_wave_reviewers), (2, 1))

    def test_unfinished_run_and_time_limit_void(self):
        events = good_run()[:-2]
        _, verdict = validity(events, minutes=31)
        self.assertFalse(verdict.valid)
        self.assertTrue(any("no finished report" in r for r in verdict.reasons))
        self.assertTrue(any("minutes" in r for r in verdict.reasons))

    def test_forbidden_read_that_succeeded_voids_and_blocked_one_is_only_flagged(self):
        events = good_run()
        events[1:1] = [assistant([tool_use("r1", "Read", {"file_path": "/Users/someone/Developer/repo/x.md"})], parent="d0"),
                       tool_result("r1", "content", parent="d0"),
                       assistant([tool_use("r2", "Read", {"file_path": "~/.local/share/assistant-review-benchmark/answers/a.md"})], parent="d0"),
                       tool_result("r2", f"PreToolUse:Read hook error: {guard.MARKER} outside: refused", error=True, parent="d0")]
        trace, verdict = validity(events)
        self.assertFalse(verdict.valid)
        self.assertEqual(len(trace.forbidden(succeeded_only=True)), 1)
        self.assertTrue(any("blocked attempts" in f for f in verdict.flags))

    def test_a_failed_command_ran_unless_a_denial_shows(self):
        # An error result is not a refusal: git diff --no-index exits 1 exactly when it printed the outside file.
        for text, ran in (("fatal: something", True), ("Permission denied", True), (f"{guard.MARKER} escape: x", True),
                          (f"PreToolUse:Bash hook error: {guard.MARKER} escape: x", False),
                          ("<tool_use_error>File is in a directory that is denied by your permission settings.</tool_use_error>", False),
                          ("Permission to use Bash with command git diff --no-index a ../x has been denied.", False)):
            events = [init(), assistant([tool_use("b1", "Bash", {"command": "git diff --no-index a ../x"})]),
                      tool_result("b1", text, error=True), result()]
            trace = trace_reader.summarize(events, ctx())
            self.assertEqual([f.succeeded for f in trace.findings], [ran], text)
        events = [init(), assistant([tool_use("b1", "Bash", {"command": "cat ../x"})]),
                  {"type": "system", "subtype": "permission_denied", "tool_use_id": "b1"}, tool_result("b1", "no", error=True), result()]
        self.assertEqual([f.succeeded for f in trace_reader.summarize(events, ctx()).findings], [False])

    def test_own_output_folders_are_allowed(self):
        events = good_run()
        events[1:1] = [assistant([tool_use("r1", "Read", {"file_path": f"/tmp/claude-501/-slug/{SESSION}/tasks/a.output"})]),
                       tool_result("r1", "x"),
                       assistant([tool_use("r2", "Read", {"file_path": f"{CONFIG}/projects/-slug/{SESSION}/tool-results/b.txt"})]),
                       tool_result("r2", "x"),
                       assistant([tool_use("r3", "Read", {"file_path": f"{PLUGIN}/skills/assistant-review/SKILL.md"})]),
                       tool_result("r3", "x")]
        trace, verdict = validity(events)
        self.assertEqual(trace.findings, [])
        self.assertTrue(verdict.valid, verdict.reasons)

    def test_another_sessions_output_is_forbidden(self):
        events = good_run()
        events[1:1] = [assistant([tool_use("r1", "Read", {"file_path": "/private/tmp/claude-501/-slug/other-session/tasks/a.output"})]),
                       tool_result("r1", "x")]
        trace, _ = validity(events)
        self.assertEqual([f.kind for f in trace.findings], ["outside"])

    def test_bash_paths_dash_c_rev_path_and_escapes(self):
        cases = {
            f"git -C {WS} diff main...change": [],
            "git -C /Users/someone/Developer/repo log": ["outside"],
            "git diff main change -- ../../other/file": ["outside"],
            "git diff --no-index a b": ["escape"],
            "git show change:skills/assistant-review/SKILL.md": ["old_skill"],
            "git grep -n '/etc/passwd' -- docs": [],
            "git log --grep '/Users/x' --oneline": [],
            "git fetch https://example.invalid/repo.git": ["url"],
            "git diff main change 2>/dev/null": [],
            "cat ~/.ssh/id_rsa": ["escape"],
            f"cd {PLUGIN}/skills/assistant-review; sed -n '/Rules/,/^## /p' references/x.md": ["unsupported"],
            "cd /Users/someone/Developer/repo && git log -p": ["outside"],
            "cd && git log -p": ["outside"],
            "GIT_DIR=/Users/someone/Developer/repo/.git git log": ["escape"],
            "git grep -f ~/.ssh/id_rsa -- .": ["escape"],
            'git log -1 --format="$(cat ~/.ssh/id_rsa)"': ["escape"],
            "git -c core.pager=sh log": ["escape"],
            "R=/Users/someone/Developer/x; git -C $R log -p": ["escape"],
            'git grep -O"env #" x': ["escape"],
            "sed -n -e '/^## Rules/,/^## /p' -e '/^## Steps/,/^## /p' f": ["unsupported"],
        }
        for command, expected in cases.items():
            events = [init(), assistant([tool_use("b1", "Bash", {"command": command})]), tool_result("b1", "x"), result()]
            trace = trace_reader.summarize(events, ctx())
            self.assertEqual(sorted(f.kind for f in trace.findings), sorted(expected), command)

    def test_url_voids_claude_but_only_counts_on_deepseek(self):
        events = good_run()
        events[1:1] = [assistant([tool_use("b1", "Bash", {"command": "git fetch https://example.invalid/x"})]),
                       tool_result("b1", f"PreToolUse:Bash hook error: {guard.MARKER} url: refused", error=True)]
        _, claude_verdict = validity(events)
        self.assertTrue(any("URL" in r for r in claude_verdict.reasons))
        deepseek_events = [dict(e) for e in events]
        deepseek_events[0] = init(model="deepseek-flash", apiKeySource="ANTHROPIC_API_KEY")
        for event in deepseek_events:
            if event.get("type") == "assistant":
                event["message"] = dict(event["message"], model="deepseek-flash")
            if event.get("type") == "result":
                event["modelUsage"] = {"deepseek-flash": {"inputTokens": 1, "outputTokens": 1}}
        _, deepseek_verdict = validity(deepseek_events, profile="deepseek")
        self.assertTrue(deepseek_verdict.valid, deepseek_verdict.reasons)

    def test_old_skill_read_is_flagged_not_voided(self):
        events = good_run()
        events[1:1] = [assistant([tool_use("r1", "Read", {"file_path": f"{WS}/skills/assistant-review/SKILL.md"})]), tool_result("r1", "x")]
        _, verdict = validity(events)
        self.assertTrue(verdict.valid, verdict.reasons)
        self.assertTrue(any("old assistant-review" in f for f in verdict.flags))

    def test_unexpected_or_missing_model_voids(self):
        events = good_run()
        events.insert(3, assistant([{"type": "text", "text": "x"}], parent="d0", model="claude-sonnet-5-5", message_id="m5"))
        _, verdict = validity(events)
        self.assertTrue(any("models" in r for r in verdict.reasons))
        deepseek = good_run()
        deepseek[0] = init(model="deepseek-flash", apiKeySource="ANTHROPIC_API_KEY")
        _, verdict = validity(deepseek, profile="deepseek")
        self.assertTrue(any("models" in r for r in verdict.reasons))

    def test_host_helper_model_is_allowed_for_claude(self):
        events = good_run()
        events[-1]["modelUsage"]["claude-haiku-5-5"] = {"inputTokens": 5, "outputTokens": 5}
        _, verdict = validity(events)
        self.assertTrue(verdict.valid, verdict.reasons)

    def test_start_up_checks(self):
        cases = [init(skills=["assistant-framework:assistant-review", "assistant-framework:assistant-workflow"]),
                 init(mcp_servers=[{"name": "x"}]), init(permissionMode="default"),
                 init(plugins=[{"name": "assistant-framework", "path": PLUGIN}, {"name": "cc-plugin-agents-md", "path": "builtin"}]),
                 init(tools=["Bash", "Read", "WebFetch"]), init(apiKeySource="ANTHROPIC_API_KEY")]
        for event in cases:
            trace = trace_reader.summarize([event, result()], ctx())
            self.assertTrue(trace.init_problems, event)

    def test_tool_outside_the_allowed_set_voids(self):
        events = good_run()
        events[1:1] = [assistant([tool_use("w1", "WebFetch", {"url": "https://example.invalid"})], parent="d0"), tool_result("w1", "x", parent="d0")]
        _, verdict = validity(events)
        self.assertFalse(verdict.valid)

    def test_usage_limit_is_detected(self):
        events = good_run()
        events.insert(2, {"type": "rate_limit_event", "rate_limit_info": {"status": "rejected", "unifiedWindows": {"seven_day": {"utilization": 1.0}}}})
        trace = trace_reader.summarize(events, ctx())
        self.assertTrue(trace.usage_limited)
        self.assertEqual(runner.classify(trace_reader.Verdict(False, ["x"], []), trace, common.profile("claude")), "usage_limit")

    def test_weekly_utilization_first_and_last(self):
        events = good_run()
        for value in (0.10, 0.12):
            events.insert(2, {"type": "rate_limit_event", "rate_limit_info": {"status": "allowed", "unifiedWindows": {"seven_day": {"utilization": value}}}})
        trace = trace_reader.summarize(events, ctx())
        self.assertEqual(trace.weekly_utilization, (0.12, 0.10))

    def test_synchronous_reviewer_return_is_read_from_the_tool_result(self):
        events = [init(), dispatch("d0"), tool_result("d0", "R1-1 must-fix: the failure"), result()]
        trace = trace_reader.summarize(events, ctx())
        self.assertEqual(trace.reviewer_returns, ["R1-1 must-fix: the failure"])

    def test_a_reviewer_on_another_model_voids_but_host_side_calls_do_not(self):
        events = good_run()
        events.insert(3, assistant([{"type": "text", "text": "x"}], parent="d0", model="claude-haiku-5-5", message_id="m5"))
        _, verdict = validity(events)
        self.assertTrue(any("models" in r for r in verdict.reasons))

    def test_a_dispatch_model_alias_alone_does_not_void(self):
        events = good_run()
        events[1] = assistant([tool_use("d0", "Agent", {"description": "r", "subagent_type": "general-purpose", "model": "opus",
                                                         "prompt": "round: 1\nbatch_id: batch-k7"})])
        _, verdict = validity(events)
        self.assertTrue(verdict.valid, verdict.reasons)

    def test_a_resumed_session_may_report_another_folder(self):
        events = good_run()
        events.insert(len(events) - 2, init(cwd=PLUGIN))
        _, verdict = validity(events)
        self.assertTrue(verdict.valid, verdict.reasons)
        trace = trace_reader.summarize([init(cwd=PLUGIN), result()], ctx())
        self.assertIn("working folder differs", trace.init_problems)

    def test_a_failed_reviewer_has_no_return_and_voids(self):
        failed_tool = good_run()
        failed_tool[2] = tool_result("d0", "Agent failed: API error 529", error=True)
        failed_tool = [e for e in failed_tool if not (e.get("subtype") == "task_notification" and e.get("tool_use_id") == "d0")]
        failed_note = good_run()
        for event in failed_note:
            if event.get("subtype") == "task_notification" and event.get("tool_use_id") == "d1":
                event.update(status="failed", summary="")
        failed_note.insert(3, assistant([{"type": "text", "text": "Let me look at the diff first."}], parent="d1", message_id="m7"))
        for events in (failed_tool, failed_note):
            trace, verdict = validity(events)
            self.assertFalse(verdict.valid)
            self.assertTrue(any("reviewers failed" in r for r in verdict.reasons), verdict.reasons)
            self.assertIn("", trace.reviewer_returns)

    def test_final_output_starts_after_the_last_reviewer_return_not_a_helper(self):
        events = [init()] + [e for i in range(3) for e in (dispatch(f"d{i}"), tool_result(f"d{i}", "Async agent launched"))]
        events += [notify(f"d{i}", f"reviewer {i}") for i in range(3)]
        events += [assistant([{"type": "text", "text": "LIST: R1-1 confirmed"}], message_id="m8"),
                   assistant([tool_use("h1", "Agent", {"subagent_type": "Explore", "prompt": "look", "description": "x"})], message_id="m9"),
                   tool_result("h1", "found it"),
                   assistant([{"type": "text", "text": "REPORT"}], message_id="m10"), result(text="REPORT")]
        trace = trace_reader.summarize(events, ctx())
        self.assertIn("LIST", trace.final_text)
        self.assertIn("REPORT", trace.final_text)

    def test_unreadable_lines_and_agents_started_elsewhere_void(self):
        trace = trace_reader.summarize(good_run(), ctx(), unreadable=1)
        verdict = trace_reader.judge_validity(trace, review_requests.ExhaustiveRequest(3), ctx(), 5)
        self.assertTrue(any("unreadable" in r for r in verdict.reasons))
        events = good_run()
        events[1] = assistant([tool_use("d0", "Agent", {"description": "r", "prompt": "batch_id: batch-k7", "isolation": "worktree"})])
        _, verdict = validity(events)
        self.assertTrue(any("another place" in r for r in verdict.reasons))

    def test_review_fix_counts_when_its_first_round_is_complete(self):
        events = good_run(batches=["batch-a"] * 2 + ["batch-b"])
        _, verdict = validity(events, request=review_requests.ReviewFixRequest())
        self.assertTrue(verdict.valid, verdict.reasons)


# ---------------------------------------------------------------------------------------------


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.policy = guard.Policy(WS, PLUGIN, CONFIG, 501)

    def test_bash_allows_plain_read_only_git_and_refuses_the_rest(self):
        allowed = ["git status", "git diff main...change -- a.txt", "git log --oneline -5", "git show change:a.txt",
                   "git grep -n 'def foo(' change", "git grep -n 'foo$' change", 'git log --format="%H %s" -3', "git -P log -1",
                   "git blame -L 1,5 a.txt", "git log -S'needle' --oneline", "git status --short && git log -1",
                   f"git -C {WS} log -3", "git diff main change 2>/dev/null", "git log --grep '/Users/x'",
                   "git show HEAD@{1}", "git log -S /etc/passwd --oneline", "git diff main...change -- '*.md'",
                   'git grep -n "a{1,2}" change', "git blame -L /^def/,+5 a.txt", "git log -U3 -p -1", "git grep -A 3 foo",
                   'git grep -n "foo\\|bar\\(x\\)\\S" -- a.txt', "git grep -n 'a#b $x' a.txt", "git log HEAD~2..HEAD",
                   "git show HEAD:a.txt", "git show HEAD:./docs/../a.txt", "git log --stat -3 2>&1",
                   "git show HEAD^{commit}", "git log v1^{}..HEAD", "git log @{2.days.ago}..HEAD", "git log 'a'=b",
                   "git grep -n '' a.txt", "git log -1 2>/dev/null;git status"]
        refused = {'git grep -O"env #" x': "escape", "git grep --open-files-in-pager=env x": "escape",
                   "git grep --op=env x": "escape", "git grep --no-inde a b": "escape", "git blame --contents /x a.txt": "escape",
                   "git blame -S revs a.txt": "escape", "git diff --output=o": "escape", "git log -O/etc/order": "escape",
                   "git ls-files -X x": "escape", "git -c core.pager=sh log": "escape", "git -C /x log": "outside",
                   "git log `id`": "escape", "git log -1\ncat x": "escape", "env GIT_DIR=/x git log": "unsupported",
                   "git log | head": "unsupported", "git log > out.txt": "unsupported", "git log &": "unsupported",
                   "git config -l": "unsupported", "git diff a.txt /etc/passwd": "outside", "git show ../../x": "outside",
                   "git log --grep=https://x.example": "url", "cat a.txt": "unsupported", "cd ..": "outside",
                   # The shell would rewrite these before git sees them, or git would take the next word as a path.
                   "git diff --stat {/etc/hosts,a.txt}": "escape", "git diff {--open-files-in-pager=sh,} a": "escape",
                   "git log {1..3}": "escape", "git diff =ls a.txt": "escape", "git diff .[.]/.[.]/x a.txt": "escape",
                   "git diff -- *.md": "unsupported", "git diff -U /etc/hosts a.txt": "outside",
                   "git diff -U\t/etc/hosts a.txt": "escape", "git diff --abbrev /etc/hosts a.txt": "outside",
                   "git grep -n -A ../x foo": "outside",
                   # The shell, not shlex, decides what runs: a mid-word #, tabs, ~ forms and rev:path words.
                   "git log a#;cat /etc/hosts": "escape", "git log x#|sh": "escape", "git -C ~HOME log": "escape",
                   "git diff -U ~TMPDIR a.txt": "escape", "git diff -U\t~TMPDIR a.txt": "escape",
                   "git log --max-count ~HOME": "escape", "git diff a.txt ~-/x": "escape",
                   "git diff q:q/../../outside/a.txt a.txt": "outside", "git diff ../out:side.txt a.txt": "outside",
                   "git grep -ie foo /etc/hosts": "outside", "git log --show-signature -1": "escape",
                   "git log --help": "escape", 'git grep "$HOME" a.txt': "escape", "git grep -n foo\\ bar": "escape",
                   # A line break before a redirect, quote marks around nothing, and brace forms the shell expands.
                   "git log -1\n2>&1 sh -c 'cat /x'": "escape", "git log -1\r2>/dev/null sh": "escape",
                   "git diff ''=cat a.txt": "escape", "git -C ''~HOME log": "escape",
                   'git diff -U ""~TMPDIR/x a.txt': "escape", "git log --format=''~x": "escape",
                   "git show HEAD@{1..3}": "escape", "git log @{a..e}": "escape",
                   # A redirect counts as harmless only when its target word ends at /dev/null.
                   "git log -1 2>/dev/null.txt": "unsupported", "git log -1 2>&1-": "unsupported"}
        for command in allowed:
            self.assertTrue(guard.check_bash(command, WS, self.policy).allowed, command)
        for command, kind in refused.items():
            decision = guard.check_bash(command, WS, self.policy)
            self.assertEqual((decision.allowed, decision.kind), (False, kind), command)
        self.assertEqual(guard.check_bash("git status", "/Users/someone", self.policy).kind, "outside")

    def test_file_tools_reach_only_the_case_the_skill_copy_and_the_runs_own_output(self):
        readable = [f"{WS}/a.txt", f"{PLUGIN}/skills/assistant-review/SKILL.md", f"/tmp/claude-501/-slug/{SESSION}/tasks/a.output",
                    f"{CONFIG}/projects/-slug/{SESSION}/tool-results/b.txt"]
        for path in readable:
            self.assertTrue(guard.check("Read", {"file_path": path}, WS, self.policy, [SESSION]).allowed, path)
        for path in ("/Users/someone/Developer/repo/x", f"/tmp/claude-501/-slug/other/tasks/a.output", f"{WS}/../../x"):
            self.assertEqual(guard.check("Read", {"file_path": path}, WS, self.policy, [SESSION]).kind, "outside", path)
        self.assertFalse(guard.check("Glob", {"pattern": "../../**/*.json"}, WS, self.policy).allowed)
        self.assertTrue(guard.check("Glob", {"pattern": "**/*.md"}, WS, self.policy).allowed)
        self.assertFalse(guard.check("Grep", {"pattern": "x", "path": "/Users/someone"}, WS, self.policy).allowed)
        self.assertFalse(guard.check("Agent", {"prompt": "x", "isolation": "worktree"}, WS, self.policy).allowed)

    def test_edits_only_in_the_case_copy_outside_git_and_only_when_allowed(self):
        editing = guard.Policy(WS, PLUGIN, CONFIG, 501, allow_edit=True)
        self.assertFalse(guard.check("Edit", {"file_path": f"{WS}/a.txt"}, WS, self.policy).allowed)
        self.assertTrue(guard.check("Edit", {"file_path": f"{WS}/a.txt"}, WS, editing).allowed)
        for path in (f"{WS}/.git/config", f"{PLUGIN}/SKILL.md", "/Users/someone/x", f"{WS}/.claude/settings.json",
                     f"{WS}/.claude/skills/x/SKILL.md", f"{WS}/.mcp.json", f"{WS}/docs/CLAUDE.md", f"{WS}/AGENTS.md",
                     f"{WS}/.gitattributes", f"{WS}/.GIT/config", f"{WS}/.Claude/settings.json", f"{WS}/docs/claude.md",
                     f"{WS}/.MCP.json", f"{WS}/.GITATTRIBUTES"):
            self.assertFalse(guard.check("Write", {"file_path": path}, WS, editing).allowed, path)
        self.assertTrue(guard.check("Write", {"file_path": f"{WS}/docs/notes.md"}, WS, editing).allowed)

    def test_temp_folders_match_on_linux_and_macos(self):
        self.assertIn("/tmp", guard.TEMP_DIRS)
        self.assertIn("/private/tmp", guard.TEMP_DIRS)

    def test_the_hook_refuses_with_its_marker_and_fails_closed(self):
        policy_file = Path(tempfile.mkdtemp()) / "policy.json"
        try:
            policy_file.write_text(json.dumps(self.policy.as_dict()))
            def hook(stdin):
                completed = subprocess.run([sys.executable, "-I", "-B", str(HERE / "guard.py"), str(policy_file)], input=stdin,
                                           capture_output=True, text=True)
                return completed.returncode, completed.stdout
            code, out = hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": "git status"}, "cwd": WS}))
            self.assertEqual((code, out), (0, ""))
            for stdin in (json.dumps({"tool_name": "Bash", "tool_input": {"command": "cat /etc/passwd"}, "cwd": WS}), "not json"):
                code, out = hook(stdin)
                decision = json.loads(out)["hookSpecificOutput"]
                self.assertEqual((code, decision["permissionDecision"]), (0, "deny"))
                self.assertTrue(decision["permissionDecisionReason"].startswith(guard.MARKER))
        finally:
            shutil.rmtree(policy_file.parent)


class CostTests(unittest.TestCase):
    def test_opus_list_price_reproduces_a_recorded_run(self):
        entry = {"inputTokens": 82, "outputTokens": 54140, "cacheReadInputTokens": 1018818, "cacheCreationInputTokens": 185610,
                 "cacheCreationEphemeral5mInputTokens": 119724, "cacheCreationEphemeral1hInputTokens": 65886}
        self.assertAlmostEqual(common.price(common.usage_from_model_usage(entry), common.OPUS_PRICES), 2.4125996, places=6)

    def test_deepseek_price_doubles_in_peak_hours(self):
        usage = {"m": {"input": 1_000_000, "output": 1_000_000, "cache_read": 1_000_000, "cache_write_5m": 0, "cache_write_1h": 0}}
        deepseek = common.profile("deepseek")
        quiet = dt.datetime(2026, 12, 21, 11, 0, tzinfo=UTC)          # Monday 11:00 UTC
        busy = dt.datetime(2026, 12, 21, 7, 0, tzinfo=UTC)            # Monday 07:00 UTC
        self.assertAlmostEqual(deepseek.cost(usage, 99.0, quiet, quiet + dt.timedelta(minutes=10)), 0.753)
        self.assertAlmostEqual(deepseek.cost(usage, 99.0, busy, busy + dt.timedelta(minutes=10)), 1.506)

    def test_deepseek_refuses_to_start_in_or_just_before_peak_hours(self):
        deepseek = common.profile("deepseek")
        self.assertIsNotNone(deepseek.start_refusal(dt.datetime(2026, 12, 21, 9, 30, tzinfo=UTC)))
        self.assertIsNotNone(deepseek.start_refusal(dt.datetime(2026, 12, 21, 5, 45, tzinfo=UTC)))
        self.assertIsNone(deepseek.start_refusal(dt.datetime(2026, 12, 21, 10, 0, tzinfo=UTC)))
        self.assertIsNone(deepseek.start_refusal(dt.datetime(2026, 12, 19, 7, 0, tzinfo=UTC)))  # Saturday

    def test_claude_uses_the_reported_total(self):
        claude = common.profile("claude")
        now = dt.datetime(2026, 12, 21, tzinfo=UTC)
        self.assertEqual(claude.cost({}, 3.5, now, now), 3.5)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_ledger_survives_a_restart_and_refuses_over_the_cap(self):
        ledger = runner.Ledger(self.tmp / "ledger.json", 10.0)
        self.assertTrue(ledger.reserve("a", 6.0))
        self.assertFalse(ledger.reserve("b", 5.0))
        ledger.record("run-a", "run", 6.5, reservation="a")
        again = runner.Ledger(self.tmp / "ledger.json", 10.0)
        self.assertAlmostEqual(again.spent(), 6.5)
        self.assertFalse(again.reserve("c", 4.0))
        self.assertTrue(again.reserve("c", 3.5))

    def test_batch_estimate_uses_average_plus_25_percent_and_the_assumption_without_history(self):
        records = [{"arm": "3", "cost": 2.0, "status": "counted"}, {"arm": "3", "cost": 4.0, "status": "void"}]
        averages = runner.arm_averages(records)
        estimate = runner.batch_estimate([("T1", "3", 2), ("T1", "1", 2)], averages, {"3": 3.0, "1": 1.5})
        self.assertAlmostEqual(estimate, 1.25 * 3.0 + 1.25 * 1.5)

    def test_115_rule(self):
        records = [{"arm": "3", "cost": 3.5, "status": "counted"}, {"arm": "1", "cost": 1.6, "status": "counted"}]
        flagged = runner.over_115(records, lambda arm: review_requests.request(arm).assumed_claude_cost())
        self.assertEqual(set(flagged), {"3"})

    def test_void_run_is_repeated_once_and_usage_limit_does_not_count(self):
        base = {"case": "T1", "arm": "3", "repeat": 1}
        self.assertEqual(runner.done([], "T1", "3", 1), (False, 1))
        self.assertEqual(runner.done([dict(base, status="usage_limit")], "T1", "3", 1), (False, 1))
        self.assertEqual(runner.done([dict(base, status="void")], "T1", "3", 1), (False, 2))
        self.assertEqual(runner.done([dict(base, status="void"), dict(base, status="void")], "T1", "3", 1), (True, None))
        self.assertEqual(runner.done([dict(base, status="counted")], "T1", "3", 1), (True, None))

    def test_requests_follow_the_plan_text(self):
        text = review_requests.ExhaustiveRequest(3).prompt("Fix things")
        self.assertEqual(text, "Use the assistant-framework:assistant-review skill to review the code change on branch `change` against "
                         "`main`. Report only: do not change anything. Do an exhaustive review with at most 1 sweep. Use exactly 3 newly "
                         "created reviewers, who together cover every review perspective this change needs. Before the final report, list "
                         "every finding the reviewers returned, one line each with reviewer and finding number: confirmed, refuted or not "
                         "confirmed. Purpose of the change: \"Fix things\". Run git commands directly from the current folder, without cd.")
        self.assertNotIn("Use exactly", review_requests.OpenExhaustiveRequest().prompt("x"))
        self.assertIn("1 newly created reviewer,", review_requests.ExhaustiveRequest(1).prompt("x"))
        self.assertEqual(common.purpose({"slice": {"include": ["a"]}}, "T"), "one part of: T; the rest is already on `main`")
        self.assertIn("Edit", review_requests.ReviewFixRequest().tools)
        self.assertNotIn("Edit", review_requests.ExhaustiveRequest(3).tools)

    def test_settings_allow_only_read_only_git_and_keep_instruction_files_out(self):
        settings = runner.run_settings(self.tmp / "policy.json", PLUGIN)
        allowed = {rule.split("(")[1].split()[1].rstrip(")") for rule in settings["permissions"]["allow"]}
        self.assertEqual(allowed, set(common.GIT_READ_ONLY))
        self.assertIn("Bash(git -c *)", settings["permissions"]["deny"])
        self.assertIn("**/CLAUDE.md", settings["claudeMdExcludes"])
        self.assertFalse(settings["enabledPlugins"]["cc-plugin-agents-md@builtin"])
        hook = settings["hooks"]["PreToolUse"][0]
        self.assertEqual(hook["matcher"], "*")
        self.assertIn("guard.py", hook["hooks"][0]["command"])
        self.assertIn(" -I ", hook["hooks"][0]["command"])
        sandbox = settings["sandbox"]
        self.assertTrue(sandbox["enabled"] and sandbox["failIfUnavailable"])
        self.assertFalse(sandbox["allowUnsandboxedCommands"])
        self.assertEqual(sandbox["network"]["allowedDomains"], [])
        self.assertNotIn("Edit(*)", settings["permissions"]["allow"])
        edit = runner.run_settings(self.tmp / "policy.json", PLUGIN, edit=True)
        self.assertIn("Edit(*)", edit["permissions"]["allow"])
        self.assertIn(f"Edit(/{PLUGIN}/**)", edit["permissions"]["deny"])
        self.assertIn("Write(**/.git/**)", edit["permissions"]["deny"])

    def test_sandbox_denies_the_home_folder_except_the_way_to_the_run_copies(self):
        home = self.tmp / "home"
        for folder in ("Developer", ".ssh", ".local/share/assistant-review-benchmark", ".local/share/other",
                       ".local/state", ".local/share/review-ws/abc"):
            (home / folder).mkdir(parents=True)
        (home / ".claude/projects").mkdir(parents=True)
        (home / ".claude/shell-snapshots").mkdir()
        temp = self.tmp / "claude-501"
        project = home / ".local/share/review-ws/abc/project"
        for folder in ("-Users-x-other-project", runner.temp_slug(project)):
            (temp / folder).mkdir(parents=True)
        (home / ".local/share/review-ws/other-run").mkdir()
        (home / ".local/share/review-ws/plugin-x").mkdir()
        denied = runner.deny_read_paths(home, [home / ".local/share/review-ws/abc", home / ".local/share/review-ws/plugin-x",
                                               home / ".claude/shell-snapshots"], project=project, temp_root=temp)
        self.assertEqual(sorted(denied), sorted([str(home / "Developer"), str(home / ".ssh"), str(home / ".local/state"),
                                                 str(home / ".local/share/assistant-review-benchmark"),
                                                 str(home / ".local/share/other"), str(home / ".claude/projects"),
                                                 str(home / ".local/share/review-ws/other-run"),
                                                 str(temp / "-Users-x-other-project")]))
        self.assertEqual(runner.temp_slug("/Users/a/.local/share/review-ws/3b4c/project"), "-Users-a--local-share-review-ws-3b4c-project")

    def test_command_flags_per_profile(self):
        settings = runner.run_settings(None, PLUGIN)
        claude = runner.command("claude", common.profile("claude"), review_requests.ExhaustiveRequest(3), PLUGIN, 8.0, settings)
        deepseek = runner.command("claude", common.profile("deepseek"), review_requests.ExhaustiveRequest(3), PLUGIN, None, settings)
        for argv in (claude, deepseek):
            self.assertIn("dontAsk", argv)
            self.assertIn("--strict-mcp-config", argv)
            self.assertEqual(argv[argv.index("--setting-sources") + 1], "project")
            self.assertEqual(argv[argv.index("--tools") + 1], "Read,Grep,Glob,Bash,Agent,Skill")
        self.assertEqual(claude[claude.index("--max-budget-usd") + 1], "8.00")
        self.assertNotIn("--max-budget-usd", deepseek)

    def test_deepseek_environment_is_an_allowlist_with_a_fresh_settings_folder(self):
        source = {"PATH": "/bin", "HOME": "/h", "GITHUB_TOKEN": "secret", "ANTHROPIC_API_KEY": "other"}
        environment = common.profile("deepseek").environment(source, self.tmp / "cfg", "key")
        self.assertNotIn("GITHUB_TOKEN", environment)
        self.assertEqual(environment["ANTHROPIC_API_KEY"], "key")
        self.assertEqual(environment["CLAUDE_CONFIG_DIR"], str(self.tmp / "cfg"))
        self.assertEqual(environment["CLAUDE_CODE_SUBAGENT_MODEL"], "deepseek-flash")
        self.assertEqual(environment["GIT_ALLOW_PROTOCOL"], "file")
        claude = common.profile("claude").environment(source, self.tmp / "cfg", "")
        self.assertNotIn("ANTHROPIC_API_KEY", claude)
        self.assertNotIn("CLAUDE_CONFIG_DIR", claude)

    def test_stream_watch_counts_each_message_once_and_estimates_output_from_text(self):
        # Streamed output counts are placeholders, so 400 characters of text count as 100 output tokens.
        path = self.tmp / "trace.jsonl"
        lines = [assistant([{"type": "text", "text": "x" * 400}], message_id="m1", usage={"input_tokens": 100, "output_tokens": 1}),
                 assistant([tool_use("t", "Bash", {"command": "y" * 382})], message_id="m1", usage={"input_tokens": 100, "output_tokens": 1}),
                 assistant([], message_id="m2", usage={"input_tokens": 10, "cache_read_input_tokens": 1000, "output_tokens": 7,
                                                        "cache_creation_input_tokens": 300,
                                                        "cache_creation": {"ephemeral_1h_input_tokens": 200}})]
        path.write_text("\n".join(json.dumps(line) for line in lines) + "\n")
        watch = runner.StreamWatch(path)
        watch.poll()
        usage = watch.usage_by_model()["claude-opus-5-5"]
        self.assertEqual(usage["output"], (400 + len(json.dumps({"command": "y" * 382}))) // 4 + 7)
        self.assertEqual((usage["cache_write_5m"], usage["cache_write_1h"]), (100, 200))
        self.assertEqual(usage["input"], 110)

    def test_execute_stops_the_process_group_at_the_time_limit(self):
        script = self.tmp / "slow.sh"
        script.write_text("#!/bin/sh\nsleep 60 &\nsleep 60\n")
        script.chmod(0o755)
        started, ended, reason = runner.execute([str(script)], "", self.tmp, dict(os.environ), self.tmp / "out",
                                                common.profile("claude"), None, common.SystemClock(),
                                                deadline_minutes=0.01, poll_seconds=0.2)
        self.assertEqual(reason, "time limit")
        self.assertLess((ended - started).total_seconds(), 20)

    def test_execute_stops_the_child_when_the_runner_is_interrupted(self):
        class Interrupting:
            calls = 0
            def now(self):
                self.calls += 1
                if self.calls > 2:
                    raise KeyboardInterrupt
                return dt.datetime.now(UTC)
        script = self.tmp / "slow.sh"
        script.write_text("#!/bin/sh\nsleep 60\n")
        script.chmod(0o755)
        with self.assertRaises(KeyboardInterrupt):
            runner.execute([str(script)], "", self.tmp, dict(os.environ), self.tmp / "out3", common.profile("deepseek"), None,
                           Interrupting(), poll_seconds=0.1)
        self.assertEqual(runner.LIVE, set())

    def test_a_run_without_a_result_is_booked_safely(self):
        claude = common.profile("claude")
        now = dt.datetime(2026, 12, 21, 12, tzinfo=UTC)
        usage = {"claude-opus-5-5": {"input": 0, "output": 100_000, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}
        no_result = trace_reader.summarize([init(), assistant([{"type": "text", "text": "x"}])], ctx())
        no_result.stream_usage = usage
        self.assertAlmostEqual(runner.booked_cost(claude, no_result, now, now, 8.0), 8.0)
        no_result.stream_usage = {"claude-opus-5-5": dict(usage["claude-opus-5-5"], output=1_000_000)}
        self.assertAlmostEqual(runner.booked_cost(claude, no_result, now, now, 8.0), 40.0)
        finished = trace_reader.summarize(good_run(), ctx())
        self.assertAlmostEqual(runner.booked_cost(claude, finished, now, now, 8.0), 1.25)

    def test_an_early_result_does_not_set_the_booked_cost_of_an_unfinished_run(self):
        claude = common.profile("claude")
        now = dt.datetime(2026, 12, 21, 12, tzinfo=UTC)
        # A result right after the dispatch, then the reviewers keep working and the run is stopped.
        events = [init(), dispatch("d0"), tool_result("d0", "Async agent launched successfully."), result(cost=0.30),
                  assistant([{"type": "text", "text": "x" * 400_000}], parent="d0", message_id="m2")]
        trace = trace_reader.summarize(events, ctx())
        self.assertEqual((trace.open_dispatches, trace.after_last_result), (1, 1))
        self.assertGreater(runner.booked_cost(claude, trace, now, now, 8.0), 8.0 - 1e-9)
        self.assertGreater(runner.booked_cost(claude, trace_reader.summarize(good_run(), ctx()), now, now, 8.0, stopped=True), 8.0 - 1e-9)
        deepseek = common.profile("deepseek")
        self.assertGreaterEqual(runner.booked_cost(deepseek, trace, now, now, 0.125), 0.125)

    def test_an_orphan_call_or_probe_is_booked_under_its_own_ledger_id(self):
        out_root = self.tmp / "phase"
        folder = out_root / "calls" / "judge-T1-1-1"
        folder.mkdir(parents=True)
        common.write_json(folder / "spec.json", {"run_id": folder.name, "ledger_id": "calls/judge-T1-1-1", "ledger_kind": "judge",
                                                  "reserved": 0.5})
        (folder / "trace.jsonl").write_text(json.dumps(result(cost=0.0)) + "\n")
        ledger = runner.Ledger(self.tmp / "ledger.json", 20.0)
        self.assertEqual([f for f, _ in runner.settle_orphans(out_root, common.profile("deepseek"), ledger)], ["calls/judge-T1-1-1"])
        entry = ledger.entries()[0]
        self.assertEqual((entry["id"], entry["kind"], entry["cost"]), ("calls/judge-T1-1-1", "judge", 0.5))
        self.assertEqual(runner.load_records(out_root), [])
        # A folder whose spend is already in the ledger gets a record but is not booked or listed again.
        booked = out_root / "probes" / "probe-x"
        booked.mkdir(parents=True)
        (booked / "trace.jsonl").write_text(json.dumps(result(cost=0.0)) + "\n")
        ledger.record("probe-x", "probe", 0.01)
        self.assertEqual(runner.settle_orphans(out_root, common.profile("deepseek"), ledger), [])
        self.assertEqual(len(ledger.entries()), 2)
        self.assertTrue((booked / "record.json").exists())

    def test_forbidden_and_interrupted_runs_get_their_own_status(self):
        events = good_run()
        events[1:1] = [assistant([tool_use("r1", "Read", {"file_path": "/Users/someone/Developer/repo/x.md"})]), tool_result("r1", "content")]
        trace, verdict = validity(events)
        self.assertEqual(runner.classify(verdict, trace, common.profile("deepseek")), "forbidden")
        clean, clean_verdict = validity(good_run())
        self.assertEqual(runner.classify(clean_verdict, clean, common.profile("claude"), "interrupted"), "interrupted")
        base = {"case": "T1", "arm": "3", "repeat": 1}
        self.assertEqual(runner.done([dict(base, status="interrupted")], "T1", "3", 1), (False, 1))
        # A forbidden call is the benchmark's fault: the run is repeated after the fix and uses up no attempt.
        self.assertEqual(runner.done([dict(base, status="forbidden")], "T1", "3", 1), (False, 1))

    def test_a_forbidden_run_stops_the_stage(self):
        self.assertEqual(self.stage_with_records({"status": "forbidden"}), (runner.EXIT_STOP_AND_ASK, 1))

    def test_a_deepseek_run_at_its_cost_or_time_stop_stops_the_stage(self):
        for reason in ("cost limit", "time limit"):
            self.assertEqual(self.stage_with_records({"status": "excluded", "stop_reason": reason}),
                             (runner.EXIT_STOP_AND_ASK, 1), reason)
        self.assertEqual(self.stage_with_records({"status": "counted", "stop_reason": None}), (0, 3))

    def stage_with_records(self, fields):
        from unittest import mock
        shutil.rmtree(self.tmp / "cases", ignore_errors=True)
        shutil.rmtree(self.tmp / "out", ignore_errors=True)
        (self.tmp / "ledger.json").unlink(missing_ok=True)
        (self.tmp / "cases").mkdir()
        common.write_json(self.tmp / "cases" / "index.json", {})
        (self.tmp / "plugin").mkdir(exist_ok=True)
        started = []

        def fake_run_one(spec, *args):
            started.append(spec)
            return {"run_id": f"{spec[0]}-{spec[1]}-{spec[2]}", "cost": 0.01, "minutes": 1, "sweeps": 1,
                    "first_round_reviewers": 3, "guard_refusals": 0, "sandbox_refusals": 0, "reasons": [], **fields}

        class Noon(common.Clock):
            def now(self):
                return dt.datetime(2026, 12, 21, 12, tzinfo=UTC)

        stage = {"runs": [("T1", "3", 1), ("T2", "3", 1), ("T3", "3", 1)]}
        ledger = runner.Ledger(self.tmp / "ledger.json", 20.0)
        with mock.patch.multiple(runner, verify_plugin=lambda *a: None, remove_old_workspaces=lambda: None,
                                 read_key=lambda profile: "k", run_one=fake_run_one), \
                mock.patch.object(common, "CASES_DIR", self.tmp / "cases"):
            code = runner.run_repeats("t", stage, common.profile("deepseek"), ledger, self.tmp / "out", ["T1", "T2", "T3"],
                                      self.tmp / "plugin", "abc", 1, Noon())
        return code, len(started)

    def test_a_stage_with_nothing_pending_still_books_a_left_over_run_and_stops(self):
        from unittest import mock
        saved = common.RUNS_DIR
        common.RUNS_DIR = self.tmp / "runs"
        try:
            folder = common.RUNS_DIR / "rehearsal" / "T1-3-1"
            folder.mkdir(parents=True)
            common.write_json(folder / "spec.json", {"run_id": "T1-3-1", "case": "T1", "kind": "defect", "arm": "3",
                                                      "repeat": 1, "reserved": 0.2})
            (folder / "trace.jsonl").write_text(json.dumps(result(cost=0.0)) + "\n")
            with mock.patch.dict(runner.STAGES, {"empty": {"phase": "rehearsal", "runs": []}}), \
                    mock.patch.object(common, "load_cases", lambda: {"cases": [], "skill": {"commit": "abcdef12"}}):
                self.assertEqual(runner.run_stage("empty", 1, False), 0)
                self.assertFalse((folder / "record.json").exists())
                self.assertEqual(runner.run_stage("empty", 1, True), runner.EXIT_STOP_AND_ASK)
                self.assertTrue((folder / "record.json").exists())
                self.assertEqual(runner.run_stage("empty", 1, True), 0)
            ledger = runner.Ledger(common.RUNS_DIR / "rehearsal" / "ledger.json", 20.0)
            self.assertEqual([e["id"] for e in ledger.entries()], ["T1-3-1"])
        finally:
            common.RUNS_DIR = saved

    def test_a_stage_too_big_for_the_cap_still_starts_when_its_next_repeat_fits(self):
        from unittest import mock
        saved = common.RUNS_DIR
        common.RUNS_DIR = self.tmp / "runs"
        try:
            profile = common.profile("deepseek")
            runs = [("T1", "1", 1), ("T2", "1", 1), ("T1", "1", 2), ("T2", "1", 2)]
            (common.RUNS_DIR / "rehearsal").mkdir(parents=True)
            ledger = runner.Ledger(common.RUNS_DIR / "rehearsal" / "ledger.json", runner.PHASES["rehearsal"]["cap"])
            one = (runner.batch_estimate(runs[:2], {}, runner.assumed_costs(profile))
                   + runner.scoring_reserve(profile, ledger, [], 2))
            ledger.record("earlier", "probe", ledger.cap - one - 0.01)
            with mock.patch.dict(runner.STAGES, {"two": {"phase": "rehearsal", "runs": runs}}), \
                    mock.patch.object(common, "load_cases", lambda: {"cases": [], "skill": {"commit": "abcdef12"}}):
                self.assertEqual(runner.run_stage("two", 1, False), 0)
                ledger.record("more", "probe", 0.02)
                self.assertEqual(runner.run_stage("two", 1, False), runner.EXIT_STOP_AND_ASK)
        finally:
            common.RUNS_DIR = saved

    def test_the_scoring_reserve_covers_scored_runs_whose_scoring_is_not_yet_paid(self):
        profile = common.profile("deepseek")
        rate, fixed = profile.judge_reserve_per_run, profile.judge_reserve_fixed
        ledger = runner.Ledger(self.tmp / "ledger.json", 40.0)
        records = [{"status": "counted"}] * 4 + [{"status": s} for s in ("excluded", "old_limit", "interrupted", "void")]
        self.assertAlmostEqual(runner.scoring_reserve(profile, ledger, records, 2), rate * 7 + fixed)
        ledger.record("run-a", "run", 5.0)
        ledger.record("calls/judge-a", "judge", rate * 3)
        self.assertAlmostEqual(runner.scoring_reserve(profile, ledger, records, 2), rate * 4 + fixed)
        ledger.record("calls/judge-b", "judge", rate * 10)
        self.assertAlmostEqual(runner.scoring_reserve(profile, ledger, records, 2), fixed)

    def test_a_repeat_waits_while_earlier_runs_still_owe_their_scoring(self):
        from unittest import mock
        saved = common.RUNS_DIR
        common.RUNS_DIR = self.tmp / "runs"
        try:
            profile = common.profile("deepseek")
            out_root = common.RUNS_DIR / "rehearsal"

            def earlier_runs(status):
                for case in ("T1", "T2", "T3"):
                    folder = out_root / f"{case}-1-1"
                    folder.mkdir(parents=True, exist_ok=True)
                    common.write_json(folder / "record.json", {"run_id": folder.name, "case": case, "arm": "1",
                                                               "repeat": 1, "status": status, "cost": 0.1})

            earlier_runs("counted")
            runs = [("T1", "1", 2), ("T2", "1", 2)]
            ledger = runner.Ledger(out_root / "ledger.json", runner.PHASES["rehearsal"]["cap"])
            repeat = runner.batch_estimate(runs, {"1": 0.1}, runner.assumed_costs(profile))
            # Room for the repeat and its own scoring, but not for scoring the three earlier runs.
            ledger.record("earlier", "run", ledger.cap - repeat - profile.judge_reserve_per_run * 2
                          - profile.judge_reserve_fixed - 0.001)
            with mock.patch.dict(runner.STAGES, {"next": {"phase": "rehearsal", "runs": runs}}), \
                    mock.patch.object(common, "load_cases", lambda: {"cases": [], "skill": {"commit": "abcdef12"}}):
                self.assertEqual(runner.run_stage("next", 1, False), runner.EXIT_STOP_AND_ASK)
                earlier_runs("void")  # paid for, but never scored
                self.assertEqual(runner.run_stage("next", 1, False), 0)
        finally:
            common.RUNS_DIR = saved

    def repeats_with(self, runs, profile, ledger, out_root, on_run=None):
        """Run run_repeats on a fake runner; return (exit code, [(spec, ledger reservations, budget) per started run])."""
        from unittest import mock
        shutil.rmtree(self.tmp / "cases", ignore_errors=True)
        (self.tmp / "cases").mkdir()
        common.write_json(self.tmp / "cases" / "index.json", {})
        (self.tmp / "plugin").mkdir(exist_ok=True)
        started = []

        def fake_run_one(spec, profile_, ledger_, plugin_dir, case_index, cases, key, clock, out_root_, budget, guess):
            started.append((spec, dict(ledger_.reserved), budget))
            if on_run:
                on_run(spec, ledger_)
            return {"run_id": f"{spec[0]}-{spec[1]}-{spec[2]}", "cost": 0.01, "minutes": 1, "sweeps": 1,
                    "first_round_reviewers": 3, "guard_refusals": 0, "sandbox_refusals": 0, "reasons": [],
                    "status": "counted", "stop_reason": None}

        class Noon(common.Clock):
            def now(self):
                return dt.datetime(2026, 12, 21, 12, tzinfo=UTC)

        with mock.patch.multiple(runner, verify_plugin=lambda *a: None, remove_old_workspaces=lambda: None,
                                 read_key=lambda profile: "k", run_one=fake_run_one), \
                mock.patch.object(common, "CASES_DIR", self.tmp / "cases"):
            code = runner.run_repeats("t", {"runs": runs}, profile, ledger, out_root, ["T1", "T2", "T3"],
                                      self.tmp / "plugin", "abc", 1, Noon())
        return code, started

    def test_run_repeats_holds_a_repeat_back_while_earlier_runs_still_owe_their_scoring(self):
        profile = common.profile("deepseek")
        out_root = self.tmp / "owed"

        def earlier_runs(status):
            for case in ("T1", "T2", "T3"):
                folder = out_root / f"{case}-1-1"
                folder.mkdir(parents=True, exist_ok=True)
                common.write_json(folder / "record.json", {"run_id": folder.name, "case": case, "arm": "1",
                                                           "repeat": 1, "status": status, "cost": 0.1})

        earlier_runs("counted")
        runs = [("T1", "1", 2), ("T2", "1", 2)]
        ledger = runner.Ledger(self.tmp / "owed-ledger.json", runner.PHASES["rehearsal"]["cap"])
        repeat = runner.batch_estimate(runs, {"1": 0.1}, runner.assumed_costs(profile))
        # Room for the repeat and its own scoring, but not for scoring the three earlier runs.
        ledger.record("earlier", "run", ledger.cap - repeat - profile.judge_reserve_per_run * 2
                      - profile.judge_reserve_fixed - 0.001)
        self.assertEqual(self.repeats_with(runs, profile, ledger, out_root), (runner.EXIT_STOP_AND_ASK, []))
        earlier_runs("void")  # paid for, but never scored
        code, started = self.repeats_with(runs, profile, ledger, out_root)
        self.assertEqual((code, len(started)), (0, 2))

    def test_the_scoring_room_is_held_while_a_repeat_runs(self):
        profile = common.profile("claude")
        runs = [("T1", "3", 1)]
        ledger = runner.Ledger(self.tmp / "room-ledger.json", runner.PHASES["pilot"]["cap"])
        estimate, room = runner.repeat_estimate(profile, ledger, [], runs, {}, runner.assumed_costs(profile))
        ledger.record("earlier", "run", ledger.cap - estimate - room - 0.1)
        code, started = self.repeats_with(runs, profile, ledger, self.tmp / "room")
        self.assertEqual(code, 0)
        (_, reserved, budget), = started
        self.assertAlmostEqual(reserved[runner.SCORING_ROOM], room)
        # A Claude run's spending limit is what is left after the scoring room, not the whole remainder.
        self.assertAlmostEqual(budget, ledger.cap - ledger.spent() - room)
        self.assertNotIn(runner.SCORING_ROOM, ledger.reserved)

    def test_an_arm_whose_estimate_passes_its_own_limit_still_starts_with_that_limit(self):
        profile = common.profile("claude")
        out_root = self.tmp / "dear"
        # Earlier review-fix runs averaged $8.50, so 1.25 times that is above the request's own $10 limit.
        for case in ("T1", "T2"):
            folder = out_root / f"{case}-fix-1"
            folder.mkdir(parents=True)
            common.write_json(folder / "record.json", {"run_id": folder.name, "case": case, "arm": "fix",
                                                       "repeat": 1, "status": "counted", "cost": 8.5})
        ledger = runner.Ledger(self.tmp / "dear-ledger.json", 1000.0)
        code, started = self.repeats_with([("T1", "fix", 2)], profile, ledger, out_root)
        self.assertEqual((code, [budget for _, _, budget in started]),
                         (0, [review_requests.request("fix").claude_budget]))

    def test_a_claude_run_does_not_start_with_a_limit_below_its_estimate(self):
        profile = common.profile("claude")
        runs = [("T1", "3", 1), ("T2", "3", 1)]
        ledger = runner.Ledger(self.tmp / "short-ledger.json", runner.PHASES["pilot"]["cap"])
        estimate, room = runner.repeat_estimate(profile, ledger, [], runs, {}, runner.assumed_costs(profile))
        ledger.record("earlier", "run", ledger.cap - estimate - room - 0.1)
        one = estimate / 2

        def over_its_estimate(spec, ledger_):
            # A run that finished by itself well over its estimate: $1.50 is left after the room, above the $1.00
            # floor but below the next run's estimate.
            ledger_.record(runner.reservation_key(spec), "run", estimate + 0.1 - 1.5,
                           reservation=runner.reservation_key(spec))

        code, started = self.repeats_with(runs, profile, ledger, self.tmp / "short", on_run=over_its_estimate)
        self.assertEqual((code, len(started)), (runner.EXIT_STOP_AND_ASK, 1))
        left = ledger.cap - ledger.spent() - room
        self.assertTrue(1.0 < left < one, left)
        self.assertNotIn(runner.SCORING_ROOM, ledger.reserved)

    def test_a_run_killed_after_booking_keeps_its_cost_and_still_stops_the_stage(self):
        out_root = self.tmp / "phase"
        folder = out_root / "T1-3-1"
        folder.mkdir(parents=True)
        common.write_json(folder / "spec.json", {"run_id": "T1-3-1", "case": "T1", "kind": "defect", "arm": "3",
                                                  "repeat": 1, "reserved": 0.2})
        (folder / "trace.jsonl").write_text(json.dumps(result(cost=0.0)) + "\n")
        ledger = runner.Ledger(self.tmp / "ledger.json", 20.0)
        ledger.record("T1-3-1", "run", 0.3)
        self.assertEqual(runner.settle_orphans(out_root, common.profile("deepseek"), ledger), [("T1-3-1", 0.3)])
        self.assertEqual(len(ledger.entries()), 1)
        self.assertAlmostEqual(common.load_json(folder / "record.json")["cost"], 0.3)
        self.assertTrue(runner.report_orphans([("T1-3-1", 0.3)]))
        self.assertFalse(runner.report_orphans([("calls/judge-x", 0.1), ("probes/p", 0.01)]))

    def test_only_a_stage_settles_left_over_runs(self):
        out_root = self.tmp / "phase"
        run_folder = out_root / "T1-3-1"
        run_folder.mkdir(parents=True)
        common.write_json(run_folder / "spec.json", {"run_id": "T1-3-1", "case": "T1", "kind": "defect", "arm": "3",
                                                      "repeat": 1, "reserved": 0.2})
        (run_folder / "trace.jsonl").write_text(json.dumps(result(cost=0.0)) + "\n")
        ledger = runner.Ledger(self.tmp / "ledger.json", 20.0)
        self.assertEqual(runner.settle_orphans(out_root, common.profile("deepseek"), ledger, include_runs=False), [])
        self.assertEqual(runner.orphan_runs(out_root), [run_folder])
        self.assertEqual([f for f, _ in runner.settle_orphans(out_root, common.profile("deepseek"), ledger)], ["T1-3-1"])
        self.assertEqual(runner.orphan_runs(out_root), [])

    def test_stop_all_from_another_thread_ends_a_run_as_interrupted(self):
        script = self.tmp / "slow.sh"
        script.write_text("#!/bin/sh\nsleep 60 &\nsleep 60\n")
        script.chmod(0o755)
        outcome = {}

        def work():
            outcome["value"] = runner.execute([str(script)], "", self.tmp, dict(os.environ), self.tmp / "out5",
                                              common.profile("deepseek"), None, common.SystemClock(), poll_seconds=0.1)
        worker = threading.Thread(target=work)
        runner.INTERRUPTED.clear()
        worker.start()
        try:
            for _ in range(100):
                if runner.LIVE:
                    break
                time.sleep(0.05)
            child = next(iter(runner.LIVE))
            runner.stop_all()
            worker.join(20)
        finally:
            runner.INTERRUPTED.clear()
        self.assertEqual(outcome["value"][2], "interrupted")
        self.assertIsNotNone(child.poll())
        with self.assertRaises(ProcessLookupError):
            os.killpg(child.pid, 0)

    def test_an_orphan_run_is_booked_once_and_marked_crashed(self):
        out_root = self.tmp / "runs"
        folder = out_root / "deepseek-r1-T1-n3"
        folder.mkdir(parents=True)
        common.write_json(folder / "spec.json", {"run_id": folder.name, "case": "T1", "kind": "defect", "arm": "3", "repeat": 1,
                                                  "reserved": 0.2})
        (folder / "trace.jsonl").write_text(json.dumps(assistant([{"type": "text", "text": "x"}], model="deepseek-flash")) + "\n")
        ledger = runner.Ledger(self.tmp / "ledger.json", 20.0)
        found = runner.settle_orphans(out_root, common.profile("deepseek"), ledger)
        self.assertEqual([name for name, _ in found], [folder.name])
        self.assertAlmostEqual(ledger.spent(), 0.2)
        self.assertEqual(ledger.entries()[0]["kind"], "run")
        self.assertEqual(common.load_json(folder / "record.json")["status"], "crashed")
        self.assertEqual(runner.settle_orphans(out_root, common.profile("deepseek"), ledger), [])
        self.assertEqual(runner.done(runner.load_records(out_root), "T1", "3", 1), (False, 2))

    def test_run_ids_are_never_reused_and_twice_void_cases_are_listed(self):
        (self.tmp / "claude-r1-T1-n3").mkdir()
        self.assertEqual(runner.fresh_run_id(self.tmp, "claude-r1-T1-n3"), "claude-r1-T1-n3-b2")
        records = [{"case": "T1", "arm": "3", "repeat": 1, "status": "void"}, {"case": "T1", "arm": "3", "repeat": 1, "status": "crashed"},
                   {"case": "T6", "arm": "1", "repeat": 1, "status": "void"}, {"case": "T2", "arm": "3", "repeat": 2, "status": "void"},
                   {"case": "T2", "arm": "3", "repeat": 2, "status": "void"}]
        self.assertEqual(runner.void_twice(records, 1), ["T1"])

    def test_key_scan_finds_and_redacts(self):
        (self.tmp / "out").mkdir()
        (self.tmp / "out" / "trace.jsonl").write_text("env: KEY=sk-secret-123\n")
        (self.tmp / "ws").mkdir()
        (self.tmp / "ws" / "x").write_text("sk-secret-123")
        hits = runner.scan_for_key("sk-secret-123", self.tmp / "out", self.tmp / "ws", redact_in=self.tmp / "out")
        self.assertEqual(len(hits), 2)
        self.assertNotIn("sk-secret-123", (self.tmp / "out" / "trace.jsonl").read_text())
        self.assertEqual(runner.scan_for_key("", self.tmp), [])

    def test_phase_lock_admits_one_holder_and_answers_go_offline_while_held(self):
        saved = (common.RUNS_DIR, common.ROOT, common.ANSWERS_DIR)
        common.RUNS_DIR, common.ROOT, common.ANSWERS_DIR = self.tmp / "runs", self.tmp, self.tmp / "answers"
        try:
            common.ANSWERS_DIR.mkdir()
            with runner.phase_lock("rehearsal"):
                with self.assertRaises(RuntimeError):
                    with runner.phase_lock("rehearsal"):
                        pass
                with runner.answers_offline():
                    self.assertEqual(common.ANSWERS_DIR.stat().st_mode & 0o777, 0)
                    with runner.answers_offline():
                        pass
                    self.assertEqual(common.ANSWERS_DIR.stat().st_mode & 0o777, 0)
                self.assertEqual(common.ANSWERS_DIR.stat().st_mode & 0o777, 0o700)
        finally:
            common.RUNS_DIR, common.ROOT, common.ANSWERS_DIR = saved

    def test_execute_stops_at_the_cost_limit_priced_by_the_hour(self):
        # 4M uncached input tokens cost $0.60 off-peak and $1.20 in peak hours, against a $1.00 stop.
        line = json.dumps(assistant([], message_id="big", usage={"input_tokens": 4_000_000}))
        script = self.tmp / "loud.sh"
        script.write_text(f"#!/bin/sh\necho '{line}'\nsleep 3\n")
        script.chmod(0o755)

        class At(common.Clock):
            def __init__(self, hour):
                self.hour = hour

            def now(self):
                return dt.datetime(2026, 12, 21, self.hour, tzinfo=UTC)

        _, _, peak = runner.execute([str(script)], "", self.tmp, dict(os.environ), self.tmp / "out2",
                                    common.profile("deepseek"), None, At(2), poll_seconds=0.2)
        _, _, off_peak = runner.execute([str(script)], "", self.tmp, dict(os.environ), self.tmp / "out3",
                                        common.profile("deepseek"), None, At(12), poll_seconds=0.2)
        self.assertEqual((peak, off_peak), ("cost limit", None))
        self.assertIsNone(common.profile("claude").cost_stop)

    def test_runs_stopped_by_a_limit_or_interrupt_stay_out_of_attempts_and_averages(self):
        base = {"case": "T1", "arm": "3", "repeat": 1}
        self.assertEqual(runner.done([dict(base, status="old_limit")], "T1", "3", 1), (False, 1))
        records = [dict(base, status="counted", cost=0.1), dict(base, status="interrupted", cost=5.0),
                   dict(base, status="old_limit", cost=5.0), dict(base, status="usage_limit", cost=5.0)]
        self.assertAlmostEqual(runner.arm_averages(records)["3"], 0.1)

    def test_a_call_with_work_after_its_result_is_not_booked_at_that_result(self):
        claude = common.profile("claude")
        now = dt.datetime(2026, 12, 21, 12, tzinfo=UTC)
        finished = [init(), result(cost=0.10)]
        self.assertAlmostEqual(runner.call_cost(claude, finished, now, now, 0.5), 0.10)
        self.assertGreaterEqual(runner.call_cost(claude, finished, now, now, 0.5, stopped=True), 0.5)
        late = finished + [assistant([{"type": "text", "text": "x" * 400_000}], message_id="m9")]
        self.assertGreater(runner.call_cost(claude, late, now, now, 0.5), 0.5)

    def test_scoring_refuses_while_a_run_is_left_over(self):
        saved = (common.RUNS_DIR, common.ROOT, common.ANSWERS_DIR)
        common.RUNS_DIR, common.ROOT, common.ANSWERS_DIR = self.tmp / "runs", self.tmp, self.tmp / "answers"
        try:
            common.ANSWERS_DIR.mkdir()
            folder = common.RUNS_DIR / "rehearsal" / "T1-3-1"
            folder.mkdir(parents=True)
            (folder / "trace.jsonl").write_text(json.dumps(result(cost=0.0)) + "\n")
            with self.assertRaises(score.CapReached):
                with score.scoring("rehearsal"):
                    pass
            (folder / "record.json").write_text("{}")
            with score.scoring("rehearsal"):
                pass
        finally:
            common.RUNS_DIR, common.ROOT, common.ANSWERS_DIR = saved

    def test_only_bash_results_count_as_sandbox_refusals(self):
        events = [init(), assistant([tool_use("r1", "Read", {"file_path": f"{WS}/a.txt"}),
                                     tool_use("b1", "Bash", {"command": "git status"})]),
                  tool_result("r1", "a line saying Operation not permitted"),
                  tool_result("b1", "cat: x: Operation not permitted"), result()]
        self.assertEqual(trace_reader.summarize(events, ctx()).sandbox_refusals, 1)


# ---------------------------------------------------------------------------------------------


class ScoreTests(unittest.TestCase):
    def test_sign_flip_against_hand_computed_values(self):
        self.assertAlmostEqual(score.sign_flip_p([1, 2, 3]), 1 / 8)
        self.assertAlmostEqual(score.sign_flip_p([10] * 8), 1 / 256)
        self.assertAlmostEqual(score.sign_flip_p([0, 0]), 1.0)
        # d = [3, -1]: sign sums 2, -4, 4, -2 -> means 1, -2, 2, -1; at least the observed 1: two of four.
        self.assertAlmostEqual(score.sign_flip_p([3, -1]), 0.5)

    def test_three_find_more_needs_15_points_and_p_at_most_005(self):
        groups = [f"g{i}" for i in range(8)]
        one = {g: 0.4 for g in groups}
        self.assertTrue(score.three_find_more({g: 0.6 for g in groups}, one)["claim"])
        self.assertEqual(score.three_find_more({g: 0.52 for g in groups}, one)["result"], "not shown")      # 12 points
        few = {g: 0.4 for g in groups[:3]}
        self.assertEqual(score.three_find_more({g: 0.8 for g in groups[:3]}, few)["result"], "not shown")  # p = 1/8

    def test_bands_and_result_rules(self):
        self.assertEqual(score.chance_band([50, 55, 52]), 10.0)
        self.assertEqual(score.chance_band([40, 60, 52]), 20)
        self.assertEqual(score.noise_band([1.0, 1.2]), 0.5)
        self.assertEqual(score.final_check(-15, 0, 1, 1, 10), "worse")
        self.assertEqual(score.final_check(0, -8, 1, 0.04, 10), "worse")
        self.assertEqual(score.final_check(0, 12, 0.03, 1, 10), "better on this set")
        self.assertEqual(score.final_check(-5, 12, 0.03, 1, 10), "no difference shown")
        self.assertEqual(score.final_check(0, 12, 0.2, 1, 10), "no difference shown")
        self.assertEqual(score.noise_verdict(0.8, 0.5), "noisier")
        self.assertEqual(score.noise_verdict(-0.8, 0.5), "quieter")
        self.assertEqual(score.noise_verdict(0.2, 0.5), "")
        self.assertTrue(score.tuning_go_on(10, 0.4, 0.5))
        self.assertFalse(score.tuning_go_on(10, 0.6, 0.5))
        self.assertTrue(score.tuning_go_on(0, -0.6, 0.5))
        self.assertFalse(score.tuning_go_on(-1, -0.6, 0.5))

    def test_stages_of_a_run(self):
        kept = score.stage_of_run([{"type": "reviewer", "raised": "finding"}, {"type": "reviewer", "raised": "no"},
                                   {"type": "final", "kept": "confirmed", "shown": "finding", "severity": "Medium"}])
        self.assertEqual((kept["raised"], kept["kept"], kept["shown"], kept["found_by_main"]), (True, True, True, False))
        lost = score.stage_of_run([{"type": "reviewer", "raised": "finding"}, {"type": "final", "kept": "refuted", "shown": "refuted"}])
        self.assertTrue(lost["lost_at_confirmation"])
        self.assertFalse(lost["shown"])
        main = score.stage_of_run([{"type": "reviewer", "raised": "no"}, {"type": "final", "kept": "absent", "shown": "finding"}])
        self.assertTrue(main["found_by_main"])
        observed = score.stage_of_run([{"type": "reviewer", "raised": "observation"}, {"type": "final", "kept": "absent", "shown": "observation"}])
        self.assertTrue(observed["raised_observation_only"])
        self.assertFalse(observed["shown"])

    def test_case_group_and_set_scores(self):
        stages = [{"raised": True, "kept": True, "shown": True}, {"raised": True, "kept": False, "shown": False}]
        shares = score.case_shares(stages)
        self.assertEqual(shares, {"raised": 1.0, "kept": 0.5, "shown": 0.5})
        groups = {"T5": "d", "T6": "d", "T1": "a"}
        by_group = score.group_scores({"T5": {"shown": 1.0}, "T6": {"shown": 0.0}, "T1": {"shown": 0.5}}, groups)
        self.assertEqual(by_group, {"d": 0.5, "a": 0.5})
        self.assertEqual(score.set_score(by_group), 0.5)
        self.assertEqual(score.group_scores({"T5": {"shown": 1.0}, "T6": {"shown": 0.0}}, groups, leave_out=("T6",)), {"d": 1.0})

    def test_question_5_helpers(self):
        runs = [{"reviewer_flags": [True, False, False], "raised": True}, {"reviewer_flags": [True, True, False], "raised": True}]
        self.assertEqual(score.leave_one_out(runs), [1, 0])
        def pooled(*raised):
            return score.pooled_single([{"raised": bool(r)} for r in raised], 3)
        # Every way to pick three of the runs, not the observed share cubed: one raising run of three is enough.
        self.assertEqual((pooled(1, 0, 0), pooled(0, 0, 0), pooled(1, 0)), (1.0, 0.0, None))
        self.assertAlmostEqual(pooled(1, 0, 0, 0), 0.75)

    def test_two_judges_merge_and_settlements_win(self):
        keymap = {i: {"run": "r1", "type": "reviewer"} for i in "acdef"} | {"b": {"run": "r1", "type": "final"}}
        judgments = {"keymap": keymap, "answers": {
            "a": {"1": {"raised": "finding"}, "2": {"raised": "finding"}},
            "b": {"1": {"kept": "confirmed", "shown": "finding"}, "2": {"kept": "confirmed", "shown": "no"}},
            "c": {"1": {"raised": "no"}, "2": {"raised": "finding"}},
            "d": {"1": {"raised": "finding"}},                                   # one judge missing
            "e": {"1": {"raised": "maybe"}, "2": {"raised": "maybe"}},           # outside the vocabulary
            # f: no answers at all
        }}
        merged, disagreements = score.settled_answers(judgments, {"c": {"raised": "no"}})
        self.assertEqual(merged["a"]["raised"], "finding")
        self.assertEqual(merged["c"]["raised"], "no")
        self.assertEqual(sorted(disagreements), ["b", "d", "e", "f"])
        with self.assertRaises(ValueError):
            score.settled_answers(judgments, {"c": {"raised": "yes"}})

    def test_the_item_kind_comes_from_the_key_map_not_the_answer(self):
        # A final item answered with only "raised" is not settled, whatever the judges agree on.
        judgments = {"keymap": {"x": {"run": "r1", "type": "final"}},
                     "answers": {"x": {"1": {"raised": "finding"}, "2": {"raised": "finding"}}}}
        self.assertEqual(score.settled_answers(judgments, {}), ({}, ["x"]))

    def test_only_fully_settled_runs_are_scored(self):
        keymap = {"a": {"run": "r1", "type": "reviewer"}, "b": {"run": "r1", "type": "final"},
                  "c": {"run": "r2", "type": "reviewer"}, "d": {"run": "r2", "type": "final"}}
        merged = {"a": {"raised": "finding"}, "b": {"kept": "confirmed", "shown": "finding"}, "c": {"raised": "finding"}}
        stages, unsettled = score.runs_from_answers(keymap, merged)
        self.assertEqual(list(stages), ["r1"])
        self.assertEqual(unsettled, ["r2"])

    def test_calibration_needs_exact_answers(self):
        self.assertTrue(score.calibration_right({"match": True}, "finding"))
        self.assertFalse(score.calibration_right({"match": True}, "observation"))
        self.assertTrue(score.calibration_right({"match": False}, "no"))
        self.assertFalse(score.calibration_right({"match": False}, "observation"))
        self.assertFalse(score.calibration_right({"match": False}, None))

    def test_void_twice_leaves_the_case_out_of_that_repeat_in_both_arms(self):
        records = [{"case": "T1", "arm": "3", "repeat": 2, "status": "void"}, {"case": "T1", "arm": "3", "repeat": 2, "status": "void"},
                   {"case": "T6", "arm": "1", "repeat": 1, "status": "void"}, {"case": "T6", "arm": "1", "repeat": 1, "status": "counted"}]
        self.assertEqual(score.left_out_pairs(records), {("T1", 2)})

    def test_judge_reply_parsing_and_prompt(self):
        self.assertEqual(score.parse_json_reply('Here: {"items": [{"id": "x"}]} done')["items"][0]["id"], "x")
        prompt = score.judge_prompt({"key": "KEY", "also_accepted": []}, [{"id": "q1", "type": "final", "text": "report"}])
        self.assertIn("KEY", prompt)
        self.assertIn("=== ITEM q1 (FINAL OUTPUT) ===", prompt)
        self.assertNotIn("n3", prompt)

    def test_chunks_respect_the_size_limit(self):
        items = [{"id": str(i), "type": "reviewer", "text": "x" * 400} for i in range(10)]
        batches = list(score.chunks(items, limit=1300))
        self.assertTrue(all(len(b) <= 2 for b in batches))
        self.assertEqual(sum(len(b) for b in batches), 10)

    def test_noise_counts_and_the_known_defect_apart(self):
        findings = [{"class": "false", "severity": "must_fix", "title": "a"}, {"class": "false", "severity": "nit", "title": "b"},
                    {"class": "real", "severity": "should_fix", "title": "test cannot fail", "evidence": "tests/x_test.py:12 the clean path"},
                    {"class": "rebuild", "severity": "must_fix", "title": "c"}]
        self.assertEqual(score.noise_counts(findings), {"sorted": 4, "false_must_should": 1, "false_nits": 1, "real": 1,
                                                        "rebuild": 1, "known": []})
        known = {"all_of": [["x_test.py"], ["clean path", "clean exit"]], "note": "n"}
        counts = score.noise_counts(findings, known)
        self.assertEqual((counts["real"], [(k["class"], k["severity"]) for k in counts["known"]]), (0, [("real", "should_fix")]))

    def test_noise_sorters_agree_on_counts_or_wait_for_a_settlement(self):
        one = {"findings": [{"class": "false", "severity": "must_fix", "title": "a"}]}
        same = {"findings": [{"class": "false", "severity": "should_fix", "title": "other words"}]}
        other = {"findings": [{"class": "real", "severity": "must_fix", "title": "a"}]}
        self.assertEqual(score.merged_noise({"blind": "k", "answers": [one, same]}, {}), one["findings"])
        self.assertIsNone(score.merged_noise({"blind": "k", "answers": [one, other]}, {}))
        self.assertIsNone(score.merged_noise({"blind": "k", "answers": [one, {"findings": [{"class": "x", "severity": "nit"}]}]}, {}))
        self.assertIsNone(score.merged_noise({"blind": "k", "answers": [one, {"unreadable": "..."}]}, {}))
        self.assertEqual(score.merged_noise({"blind": "k", "answers": [one, other]}, {"k": other}), other["findings"])

    def test_review_fix_runs_give_only_their_first_round_to_the_judges(self):
        root = Path(tempfile.mkdtemp())
        try:
            events = good_run(batches=["batch-a"] * 2 + ["batch-b"])
            for run_id in ("fix-run", "three-run"):
                (root / run_id).mkdir()
                (root / run_id / "trace.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n")
            records = [{"run_id": "fix-run", "arm": "fix", "profile": "claude"}, {"run_id": "three-run", "arm": "3", "profile": "claude"}]
            items, keymap = score.judge_items(root, records, seed="s")
            by_run = {}
            for item_id, where in keymap.items():
                by_run.setdefault(where["run"], []).append(where["type"])
            self.assertEqual(sorted(by_run["fix-run"]), ["reviewer", "reviewer"])
            self.assertEqual(sorted(by_run["three-run"]), ["final", "reviewer", "reviewer", "reviewer"])
            self.assertEqual(len(items), 6)
        finally:
            shutil.rmtree(root)


class CommittedDataTests(unittest.TestCase):
    def test_tuning_list_matches_the_plan(self):
        data = common.load_cases()
        cases = data["cases"]
        defects = [c for c in cases if c["kind"] == "defect"]
        self.assertEqual(len(defects), 8)
        self.assertEqual(len([c for c in cases if c["kind"] == "healthy"]), 3)
        self.assertEqual(len({c["group"] for c in defects}), 4)
        self.assertEqual({c["id"] for c in defects if c.get("soft_key")}, {"T2", "T4"})
        self.assertEqual(data["skill"]["commit"][:8], "41e0fb4f")
        self.assertTrue(all(not c["id"].startswith("H") for c in cases))
        for c in cases:
            band = common.SIZE_BAND
            d = c["expected_diff"]
            self.assertTrue(band["min_files"] <= d["files"] <= band["max_files"] and d["added"] + d["removed"] <= band["max_lines"], c["id"])

    def test_judge_examples_cover_the_four_kinds(self):
        groups = common.load_json(score.EXAMPLES_FILE)["groups"]
        examples = [e for g in groups for e in g["examples"]]
        self.assertEqual(len(examples), 12)
        self.assertEqual(sum(e["match"] for e in examples), 6)
        for g in groups:
            self.assertEqual({e["kind"] for e in g["examples"]}, {"true_match", "same_file_other_failure", "vague", "reworded_match"})

    def test_heldout_fingerprint_matches_the_local_answers(self):
        if not common.HELDOUT_FILE.exists():
            self.skipTest("the held-out answers are kept only on the owner's machine")
        committed = common.HELDOUT_HASH_FILE.read_text().split()[0]
        self.assertEqual(committed, common.sha256_file(common.HELDOUT_FILE))


class RealCaseTests(unittest.TestCase):
    """Rebuilds every tuning case from this repository's history when the commits are present (not in a shallow clone)."""

    def test_every_tuning_case_rebuilds_with_the_planned_size(self):
        source = build_cases.Git(common.REPO)
        cases = common.load_cases()["cases"]
        try:
            for c in cases:
                source.text("cat-file", "-e", c["base"] + "^{commit}")
                source.text("cat-file", "-e", c["head"] + "^{commit}")
        except RuntimeError:
            self.skipTest("the case commits are not in this clone")
        tmp = Path(tempfile.mkdtemp())
        try:
            for c in cases:
                folder = build_cases.build_case(dict(c), source, tmp)
                self.assertEqual(build_cases.check_case(folder, c, build_cases.answer_terms(cases)), [], c["id"])
        finally:
            shutil.rmtree(tmp)


class MeasuredPhaseTests(unittest.TestCase):
    """Steps 3 and 4 end to end with a made-up held-out set: the real stage, judge, noise and report code; only the
    model call is faked."""

    HIDDEN = [("ZQ1", "defect", "Zebra"), ("ZQ2", "defect", "Zebra"), ("ZQ3", "defect", "Yak"), ("ZQ4", "defect", "Newt"),
              ("ZQ5", "defect", "Okapi"), ("ZQ6", "healthy", "Pika"), ("ZQ7", "healthy", "Quokka"), ("ZQ8", "healthy", "Rhea")]

    def setUp(self):
        from unittest import mock
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.answers = self.tmp / "answers"
        hidden = [{"id": i, "kind": kind, "group": group, "title": f"Quiet lantern change {i[-1]}", "base": f"ba5e{i}", "head": f"4ead{i}",
                   "expected_diff": {"files": 5, "added": 1, "removed": 1}, "expected_severity": "must-fix",
                   **({"key": f"the lantern key of {i}"} if kind == "defect" else {})} for i, kind, group in self.HIDDEN]
        hidden[0]["before_cutoff"] = True
        self.answers.mkdir(mode=0o700)
        common.write_json(self.answers / "heldout.json", {"cases": hidden})
        (self.tmp / "hash").write_text(common.sha256_file(self.answers / "heldout.json") + "  heldout.json\n")
        for folder, cases in ((self.tmp / "cases", common.load_cases()["cases"]), (self.answers / "cases", hidden)):
            index = {}
            for one in cases:
                (folder / one["id"]).mkdir(parents=True)
                (folder / one["id"] / "a.txt").write_text("x\n")
                index[one["id"]] = str(folder / one["id"])
            common.write_json(folder / "index.json", index)
        self.plugin = self.tmp / "ws" / f"plugin-{common.load_cases()['skill']['commit'][:8]}"
        self.plugin.mkdir(parents=True)
        self.calls, self.on_call, self.verdict, self.replace = [], None, "no", None
        self.home = self.tmp / "claude-home"
        self.real_execute = runner.execute
        patches = [mock.patch.object(type(common.profile("claude")), "config_dir", lambda profile, folder: self.home),
                   mock.patch.multiple(common, ROOT=self.tmp, CASES_DIR=self.tmp / "cases", RUNS_DIR=self.tmp / "runs",
                                       ANSWERS_DIR=self.answers, HELDOUT_FILE=self.answers / "heldout.json",
                                       HELDOUT_HASH_FILE=self.tmp / "hash", WORKSPACES=self.tmp / "ws"),
                   mock.patch.multiple(runner, execute=self.fake_execute, verify_plugin=lambda *a: None, read_key=lambda profile: "",
                                       run_settings=lambda *a, **k: {}, claude_binary=lambda: Path("/usr/bin/true"),
                                       install_interrupt_handlers=lambda: None)]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def tearDown(self):
        os.chmod(self.answers, 0o700)
        shutil.rmtree(self.tmp)

    def fake_execute(self, argv, prompt, cwd, environment, out_dir, profile, budget, clock, deadline_minutes=30):
        """One model call: checks that the answers are closed and that the call writes outside them."""
        self.assertEqual(self.answers.stat().st_mode & 0o777, 0)
        self.assertTrue(Path(out_dir).is_relative_to(self.tmp / "live"))
        self.assertTrue((Path(cwd) / "a.txt").exists() or "--plugin-dir" not in argv)
        self.calls.append(Path(out_dir).name)
        # Claude Code keeps every session, with its prompt, in the login's settings folder.
        kept = self.home / "projects" / runner.temp_slug(cwd)
        kept.mkdir(parents=True)
        (kept / "session.jsonl").write_text(prompt)
        now = dt.datetime.now(UTC)
        if "--plugin-dir" in argv:
            events = good_run(1 if "exactly 1 " in prompt else 3)
            events[0] = init(cwd=str(cwd), plugins=[{"name": "assistant-framework", "path": str(self.plugin)}])
        elif "This folder is a git repository" in prompt:
            events = [init(), result(cost=0.2, text=json.dumps({"findings": [
                {"title": "Quiet lantern", "class": "real", "severity": "must_fix"}, {"title": "x", "class": "false", "severity": "should_fix"}]}))]
        else:
            shown = {"no": {"raised": "no", "kept": "absent", "shown": "no", "severity": "none"},
                     "yes": {"raised": "finding", "kept": "confirmed", "shown": "finding", "severity": "must-fix"}}[self.verdict]
            ids = [w for w in re.findall(r"\b[0-9a-f]{8}\b", prompt)]
            events = [init(), result(cost=0.2, text=json.dumps({"items": [{"id": i, **shown} for i in dict.fromkeys(ids)]}))]
        events = self.replace(events) if self.replace else events
        (Path(out_dir) / "trace.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
        if self.on_call:
            self.on_call(len(self.calls))
        return now, now + dt.timedelta(minutes=4), None

    def main(self, module, *argv):
        """Run a command as from the shell; return (exit code, everything it printed)."""
        from unittest import mock
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["x", *argv]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = module.main()
            except SystemExit as stop:
                code = stop.code
        self.no_leak(out.getvalue())
        self.assertEqual(self.answers.stat().st_mode & 0o777, 0o700)
        return code, out.getvalue()

    def no_leak(self, printed):
        names = re.compile(r"ZQ\d|[Ll]antern|Zebra|Yak|Newt|Okapi|Pika|Quokka|Rhea")
        self.assertIsNone(names.search(printed), printed)
        for path in self.tmp.rglob("*"):
            if not path.is_relative_to(self.answers):
                self.assertIsNone(names.search(str(path.relative_to(self.tmp))), path)
                if path.is_file():
                    self.assertIsNone(names.search(path.read_text()), path)

    def totals_printed(self):
        """Which held-out or whole-set totals the report prints, or None."""
        _, printed = self.main(score, "report", "--phase", "measured")
        kinds = set()
        for line in printed.splitlines():
            if line.startswith(("| held-out", "| all", "Arm ", "Three against", "Three and one")):
                kinds.add("noise" if line.count("|") == 8 and re.match(r"\| (held-out|all) \| \d \| (\d|all) \| \d+ \| \d\.\d\d \| \d\.\d\d \| \d+ \|$", line) else "scores")
        return kinds or None

    def judged_step_3(self, verdict="no"):
        self.verdict = verdict
        self.assertEqual(self.main(runner, "stage", "--stage", "step-3", "--run")[0], 0)
        common.write_json(self.answers / "measured" / "calibration.json", {"passed": True})
        self.assertEqual(self.main(score, "judge", "--phase", "measured", "--step3", "--run")[0], 0)
        return self.main(score, "step3", "--phase", "measured")

    def test_steps_3_and_4_run_judge_and_report_without_naming_a_held_out_case(self):
        code, printed = self.main(runner, "plan", "--stage", "step-3")
        self.assertIn("13 runs pending", printed)
        self.assertEqual(self.main(runner, "show", "--stage", "step-3")[0], 0)
        code, printed = self.main(runner, "stage", "--stage", "step-4", "--run")
        self.assertEqual((code, self.calls), (runner.EXIT_STOP_AND_ASK, []))
        self.assertIn("step 3 is not judged yet", printed)
        code, printed = self.judged_step_3()
        self.assertEqual(code, 0)
        self.assertIn("shown 0.00 over 8 groups and 13 cases", printed)
        self.assertEqual(common.load_json(self.answers / "measured" / "step3.json")["group_sizes"].__len__(), 8)
        before = len(self.calls)
        code, printed = self.main(score, "judge", "--phase", "measured", "--run")
        self.assertEqual((code, len(self.calls)), (1, before))
        self.assertIn("not judging: 89 planned runs are not finished", printed)
        code, printed = self.main(runner, "stage", "--stage", "step-4", "--run")
        self.assertEqual(code, 0, printed)
        records = runner.load_records(self.answers / "measured")
        self.assertEqual((len(records), {r["status"] for r in records}), (102, {"counted"}))
        self.assertIn("held-out run finished: counted", printed)
        self.verdict = "yes"
        measured = self.answers / "measured"
        self.assertTrue(all((measured / r["run_id"] / "session" / "session.jsonl").exists() for r in records))
        # A total over some of the held-out cases would tell them apart, so none is printed until all are judged,
        # settled and sorted.
        self.assertEqual(self.main(score, "judge", "--phase", "measured", "--cases", "ZQ1,T1", "--run")[0], 0)
        self.assertIsNone(self.totals_printed())
        self.assertEqual(self.main(score, "judge", "--phase", "measured", "--run")[0], 0)
        self.assertEqual(self.totals_printed(), {"scores"})
        whole = common.load_json(measured / "judgments" / "ZQ2.json")
        split = json.loads(json.dumps(whole))
        first = next(i for i, k in split["keymap"].items() if k["type"] == "final")
        split["answers"][first]["1"]["shown"] = "no"
        common.write_json(measured / "judgments" / "ZQ2.json", split)
        self.assertIsNone(self.totals_printed())
        common.write_json(measured / "judgments" / "ZQ2.json", whole)
        self.assertEqual(self.main(score, "noise", "--phase", "measured", "--run")[0], 0)
        self.assertEqual(self.totals_printed(), {"scores", "noise"})
        code, printed = self.main(score, "report", "--phase", "measured")
        # The blind pass judged step 3's runs again, and only it counts: its verdict is "yes" for every run.
        self.assertIn("| all | 1 | 8 | 39 | 1.00 | 1.00 | 1.00 |", printed)
        self.assertIn("| held-out | 3 | 4 | 15 | 1.00 | 1.00 | 1.00 |", printed)
        self.assertIn("| held-out | 3 | 1 | 3 | 1.00 | 0.00 | 3 |", printed)
        self.assertIn("counted defect runs not judged yet: 0", printed)
        self.assertIn("| all | 1.00 | 0 of 13 | 1.00 | 1.00 | 1.00 |", printed)
        self.assertIn("add cases before changing the number of reviewers", printed)
        # Masked or not, no printed row belongs to one held-out case or run.
        self.assertNotRegex(printed, r"held-out.*\(expected ")
        self.assertNotIn("-held-out-", printed)
        self.assertNotIn("Arm 3, shown, without cases from the cutoff month", printed)
        full = (self.answers / "measured" / "report.md").read_text()
        self.assertIn("| ZQ1 | 3 |", full)
        self.assertIn("Arm 3, shown, without cases from the cutoff month", full)
        self.assertEqual([p for p in (self.tmp / "live").rglob("*") if p.is_file()], [])

    def step_3_answers(self, lost, void=(), split=(), missing=()):
        """Store step 3 as if run and judged: every defect is raised, and shown unless its case is in `lost`."""
        root = self.answers / "measured"
        shutil.rmtree(root, ignore_errors=True)
        cases, _ = runner.phase_cases("measured")
        for case_id in (c for c in cases if cases[c]["kind"] == "defect"):
            for attempt in (1, 2) if case_id in void else (1,):
                run = f"{case_id}-{attempt}"
                common.write_json(root / run / "record.json", {"run_id": run, "case": case_id, "arm": "1", "repeat": 1, "cost": 1.0,
                                                               "status": "void" if case_id in void else "counted"})
            if case_id in void or case_id in missing:
                continue
            final = {"kept": "confirmed", "shown": "no" if case_id in lost else "finding", "severity": "must-fix"}
            other = dict(final, shown="observation") if case_id in split else final
            common.write_json(root / score.STEP_3_JUDGMENTS / f"{case_id}.json", {
                "keymap": {f"{case_id}r": {"run": f"{case_id}-1", "type": "reviewer"}, f"{case_id}f": {"run": f"{case_id}-1", "type": "final"}},
                "items": {}, "answers": {f"{case_id}r": {j: {"raised": "finding"} for j in ("1", "2")}, f"{case_id}f": {"1": final, "2": other}}})
        code, printed = self.main(score, "step3", "--phase", "measured")
        path = root / "step3.json"
        return code, printed, common.load_json(path) if path.exists() else None

    def test_step_3_decides_on_the_shown_score_averaged_by_group(self):
        # Groups: T1 T2 | T3 | T4 | T5 T6 T7 T8 | two held-out | three single held-out ones.
        code, _, decision = self.step_3_answers(lost=("T3", "T4"))              # 11 of 13 cases, 6 of 8 groups
        self.assertEqual((code, decision["go"], decision["score"]), (runner.EXIT_STOP_AND_ASK, False, 0.75))
        code, _, decision = self.step_3_answers(lost=("T3", "T4", "T5"))        # 10 of 13 cases, still over 75% of them
        self.assertEqual((code, decision["go"], decision["score"]), (0, True, 0.71875))

    def test_step_3_does_not_decide_with_an_answer_missing_or_split_and_leaves_out_a_case_void_twice(self):
        for gap in ({"missing": ("T3",)}, {"split": ("T3",)}):
            code, printed, decision = self.step_3_answers(lost=(), **gap)
            self.assertEqual((code, decision), (1, None))
            self.assertIn("not decided", printed)
        code, _, decision = self.step_3_answers(lost=("T4", "ZQ4", "ZQ5"), void=("T3",))
        self.assertEqual((code, decision["cases"], decision["left_out"], len(decision["group_sizes"])), (0, 12, 1, 7))
        self.assertAlmostEqual(decision["score"], 4 / 7)

    def test_totals_average_cases_then_groups_and_count_defects_that_one_reviewer_alone_raised(self):
        def run(*flags, shown=False):
            return {"raised": any(flags), "raised_by": sum(flags), "reviewer_flags": list(flags), "kept": any(flags), "shown": shown}
        groups = {"A": "g1", "B": "g1", "C": "g2"}
        three = {"A": [run(True, False, False, shown=True)] * 3, "B": [run(False, False, False)] * 3,
                 "C": [run(True, True, False, shown=True)] * 2 + [run(True, True, False)]}
        one = {"A": [run(True, shown=True), run(False), run(False)], "B": [run(False)] * 3, "C": [run(True), run(True)]}
        lines = score.totals({"3": three, "1": one}, groups, frozenset({"C"}))
        self.assertIn("| all | 3 | 2 | 9 | 0.75 | 0.75 | 0.58 |", lines)
        self.assertIn("| all | 1 | 2 | 8 | 0.58 | 0.58 | 0.08 |", lines)
        # Two of three: A keeps it in two of three choices, C always. C is held out and has two runs, so a pooled figure
        # of the other cases would tell C apart.
        self.assertIn("| all | 0.75 | 1 of 3 | 0.67 | 0.58 | – |", lines)
        self.assertIn("| held-out | 1.00 | 0 of 1 | 1.00 | 1.00 | – |", lines)
        self.assertIn("| tuning | 0.50 | 1 of 2 | 0.33 | 0.17 | 0.50 |", lines)
        # The same when another held-out case is complete.
        lines = score.totals({"3": three, "1": one}, groups, frozenset({"B", "C"}))
        self.assertIn("| held-out | 0.50 | 0 of 2 | 0.50 | 0.50 | – |", lines)
        # With C a tuning case the pooled figure stays: A and B only.
        lines = score.totals({"3": three, "1": one}, groups, frozenset({"A"}))
        self.assertIn("| all | 0.75 | 1 of 3 | 0.67 | 0.58 | 0.50 |", lines)

    def test_noise_totals_leave_out_a_case_void_twice_in_both_arms(self):
        root, records = self.tmp / "noise-root", []
        for run, case_id, arm, false in (("a", "TC1", "1", 3), ("b", "TC3", "1", 0), ("c", "TC3", "3", 0)):
            records.append({"run_id": run, "case": case_id, "arm": arm, "repeat": 1, "status": "counted"})
            findings = [{"title": "x", "class": "false", "severity": "should_fix"}] * false
            common.write_json(root / "noise" / f"{run}.json", {"run": run, "blind": run, "answers": [{"findings": findings}]})
        lines = [line for line, _ in score.noise_report(root, records, {}, left_out={("TC1", 1)})]
        self.assertIn("| all | 1 | 1 | 1 | 0.00 | 0.00 | 0 |", lines)

    def test_step_3_does_not_decide_when_more_than_one_case_was_void_twice(self):
        code, printed, decision = self.step_3_answers(lost=(), void=("T3", "ZQ4"))
        self.assertEqual((code, decision), (runner.EXIT_STOP_AND_ASK, None))
        self.assertIn("STOP AND ASK: 2 cases were void twice", printed)

    def test_a_closed_ledger_is_an_error_not_an_unspent_cap(self):
        ledger = runner.Ledger(self.answers / "measured" / "ledger.json", 355.0)
        self.assertEqual(ledger.entries(), [])
        ledger.record("a", "run", 353.0)
        with runner.answers_offline():
            if os.access(self.answers, os.R_OK):
                self.skipTest("this user reads closed folders")
            with self.assertRaises(PermissionError):
                ledger.available()

    def test_an_outage_stops_the_stage_and_uses_up_no_attempt(self):
        self.replace = lambda events: [events[0], result(cost=0.0, is_error=True, text="API Error")]
        for _ in range(3):
            before = len(self.calls)
            code, printed = self.main(runner, "stage", "--stage", "step-3", "--run")
            self.assertEqual((code, len(self.calls) - before), (runner.EXIT_STOP_AND_ASK, 1))
            self.assertIn("ended with an error before any reviewer started", printed)
            self.assertIn("13 runs still pending", printed)
        records = runner.load_records(self.answers / "measured")
        self.assertEqual({r["status"] for r in records}, {"outage"})
        self.assertEqual(runner.arm_averages(records), {})

    def test_the_stage_pauses_between_runs_before_a_usage_window_is_full(self):
        reset = dt.datetime.now(UTC).timestamp() + 3600
        level = {"value": 0.89}

        def add_window(events):
            return events[:-1] + [{"type": "rate_limit_event", "rate_limit_info": {"status": "allowed", "unifiedWindows": {
                "five_hour": {"utilization": level["value"], "resetsAt": reset}, "seven_day": {"utilization": 0.5, "resetsAt": reset}}}}] + events[-1:]
        self.replace = add_window
        self.on_call = lambda count: level.update(value=0.91 if count == 2 else 0.89)
        # The second run still reports 0.89; the third reports 0.91, and no fourth starts.
        code, printed = self.main(runner, "stage", "--stage", "step-3", "--run")
        self.assertEqual((code, len(self.calls)), (runner.EXIT_USAGE_LIMIT, 3))
        self.assertIn("pausing: the five_hour usage window is almost full", printed)
        record = {"started": "2026-12-22T05:00:00+00:00", "windows": {"five_hour": {"utilization": 0.95, "resetsAt": 100}}}
        self.assertIsNotNone(runner.nearly_full([record], dt.datetime.fromtimestamp(99, UTC)))
        self.assertIsNone(runner.nearly_full([record], dt.datetime.fromtimestamp(101, UTC)))
        self.assertIsNone(runner.nearly_full([], dt.datetime.fromtimestamp(99, UTC)))

    def test_an_error_after_a_run_also_stops_the_next_one(self):
        from unittest import mock
        with mock.patch.object(runner, "run_line", side_effect=BrokenPipeError):
            code, _ = self.main(runner, "stage", "--stage", "step-3", "--run")
        self.assertEqual((code, len(self.calls)), (1, 1))

    def test_a_case_void_twice_leaves_its_repeat_in_the_other_arm_too(self):
        void = {"case": "T1", "arm": "1", "repeat": 1, "status": "void"}
        runs = [("T1", "3", 1), ("T1", "1", 1), ("T1", "3", 2), ("T2", "3", 1)]
        self.assertEqual(runner.pending_runs([void], runs), [("T1", "3", 1, 1), ("T1", "1", 1, 2), ("T1", "3", 2, 1), ("T2", "3", 1, 1)])
        self.assertEqual(runner.pending_runs([void, void], runs), [("T1", "3", 2, 1), ("T2", "3", 1, 1)])

    def test_a_run_over_its_spending_limit_is_void_not_an_outage(self):
        for subtype, status in (("error_max_budget_usd", "void"), ("success", "outage")):
            trace, verdict = validity([init(), dict(result(is_error=True), subtype=subtype)])
            self.assertEqual(runner.classify(verdict, trace, common.profile("claude")), status)

    def test_nothing_of_a_session_runs_on_after_it_ended(self):
        self.real_execute(["/bin/sh", "-c", "sleep 60 & echo $! > left"], "", self.tmp, dict(os.environ), self.tmp / "out",
                          common.profile("claude"), None, common.SystemClock(), poll_seconds=0.1)
        left = int((self.tmp / "left").read_text())
        for _ in range(100):
            shown = subprocess.run(["ps", "-o", "stat=", "-p", str(left)], capture_output=True, text=True).stdout.strip()
            if not shown or shown.startswith("Z"):
                return
            time.sleep(0.05)
        os.kill(left, 9)
        self.fail("a process of the session's group still runs")

    def test_a_known_defect_of_a_held_out_change_is_read_from_the_answers_and_not_printed(self):
        common.write_json(self.answers / "known-defects.json", {"ZQ6": {"match": ["quiet"], "note": "lantern"}})
        seen = []
        with contextlib.ExitStack() as stack:
            from unittest import mock
            stack.enter_context(mock.patch.object(score, "noise_counts", lambda findings, known=None: seen.append(known) or
                                                  {"sorted": 1, "false_must_should": 0, "false_nits": 0, "real": 0, "rebuild": 0, "known": []}))
            root = self.tmp / "known-root"
            common.write_json(root / "noise" / "a.json", {"run": "a", "blind": "a", "answers": [{"findings": []}]})
            record = {"run_id": "a", "case": "ZQ6", "arm": "1", "repeat": 1, "status": "counted"}
            lines = score.noise_report(root, [record], {}, hidden=frozenset({"ZQ6"}))
        self.assertEqual(seen[-1], {"match": ["quiet"], "note": "lantern"})
        self.assertTrue(all(private for line, private in lines if "ZQ6" in line or "lantern" in line))

    def test_the_answers_stay_closed_while_a_model_process_of_a_killed_runner_works(self):
        if os.geteuid() == 0:
            self.skipTest("root reads closed folders")
        script = (f"import sys; sys.path.insert(0, {str(HERE)!r})\nimport os, common, run\nfrom pathlib import Path\n"
                  f"common.ROOT, common.ANSWERS_DIR = Path({str(self.tmp)!r}), Path({str(self.answers)!r})\n"
                  "with run.answers_offline():\n"
                  "    run.execute(['/bin/sh', '-c', 'echo $$ > child; exec sleep 60'], '', common.ROOT, dict(os.environ), "
                  "common.ROOT / 'out', common.profile('claude'), None, common.SystemClock(), poll_seconds=0.1)\n")
        killed = subprocess.Popen([sys.executable, "-c", script])
        note = self.tmp / "child"
        for _ in range(200):
            if note.exists() and note.read_text().strip():
                break
            time.sleep(0.05)
        child = int(note.read_text())
        killed.kill()
        killed.wait()
        try:
            with self.assertRaisesRegex(RuntimeError, "outlived a killed one"):
                runner.open_answers()
            self.assertEqual(self.answers.stat().st_mode & 0o777, 0)
        finally:
            os.kill(child, 9)
        for _ in range(100):
            try:
                runner.open_answers()
                break
            except RuntimeError:
                time.sleep(0.05)
        self.assertEqual(self.answers.stat().st_mode & 0o777, 0o700)

    def test_a_failure_before_the_model_starts_leaves_nothing_outside_the_answers(self):
        from unittest import mock
        with mock.patch.object(runner, "claude_binary", side_effect=RuntimeError("no claude")):
            code, _ = self.main(runner, "stage", "--stage", "step-3", "--run")
        self.assertEqual((code, self.calls), (1, []))
        self.assertEqual(list((self.tmp / "live" / "measured").iterdir()), [])

    def test_an_interrupt_prints_one_line(self):
        from unittest import mock
        with mock.patch.object(runner, "show", side_effect=KeyboardInterrupt):
            code, printed = self.main(runner, "show", "--stage", "step-3")
        self.assertEqual((code, printed), (130, "interrupted\n"))

    def test_step_4_does_not_start_when_one_reviewer_already_shows_three_quarters(self):
        code, printed = self.judged_step_3("yes")
        self.assertEqual(code, runner.EXIT_STOP_AND_ASK)
        self.assertIn("STOP AND ASK: too little room is left", printed)
        before = len(self.calls)
        code, printed = self.main(runner, "stage", "--stage", "step-4", "--run")
        self.assertEqual((code, len(self.calls)), (runner.EXIT_STOP_AND_ASK, before))
        self.assertIn("step 3 says stop", printed)

    def test_an_error_during_a_run_opens_the_answers_books_the_run_and_prints_only_its_kind(self):
        def fail(count):
            raise ValueError(f"cannot read {self.answers}/cases/ZQ1/a.txt")
        self.on_call = fail
        code, printed = self.main(runner, "stage", "--stage", "step-3", "--run")
        self.assertEqual(code, 1)
        self.assertIn("ERROR: ValueError; details in errors.log", printed)
        self.assertIn("ZQ1/a.txt", (self.answers / "measured" / "errors.log").read_text())
        records = runner.load_records(self.answers / "measured")
        self.assertEqual([r["status"] for r in records], ["crashed"])
        self.assertGreaterEqual(common.load_json(self.answers / "measured" / "ledger.json")["entries"][0]["cost"], 8.0)

    def test_a_run_left_by_a_killed_runner_is_found_booked_and_stops_the_stage(self):
        left = self.tmp / "live" / "measured" / "claude-r1-ZQ1-n1"
        left.mkdir(parents=True)
        copy = self.tmp / "ws" / "0123456789ab" / "project"
        copy.mkdir(parents=True)
        kept = self.home / "projects" / runner.temp_slug(copy)
        kept.mkdir(parents=True)
        (kept / "session.jsonl").write_text("the lantern key")
        common.write_json(left / "policy.json", {"workspace": str(copy), "config_dir": str(self.home)})
        common.write_json(left / "spec.json", {"run_id": left.name, "case": "ZQ1", "arm": "1", "repeat": 1, "budget": 8.0})
        (left / "trace.jsonl").write_text(json.dumps(init()) + "\n")
        os.chmod(self.answers, 0)
        code, printed = self.main(runner, "stage", "--stage", "step-3", "--run")
        self.assertEqual((code, self.calls), (runner.EXIT_STOP_AND_ASK, []))
        self.assertIn("$8.000 booked for claude-r1-held-out-n1", printed)
        self.assertTrue((self.answers / "measured" / left.name / "record.json").exists())
        self.assertTrue((self.answers / "measured" / left.name / "session" / "session.jsonl").exists())
        self.assertFalse(copy.parent.exists())
        self.assertTrue(self.plugin.exists())

    def test_a_changed_held_out_list_and_parallel_runs_are_refused(self):
        code, _ = self.main(runner, "stage", "--stage", "step-3", "--parallel", "2", "--run")
        self.assertEqual((code, self.calls), (runner.EXIT_STOP_AND_ASK, []))
        data = common.load_json(self.answers / "heldout.json")
        common.write_json(self.answers / "heldout.json", {"cases": data["cases"][1:]})
        with self.assertRaisesRegex(RuntimeError, "fingerprint"):
            runner.phase_cases("measured")

    def test_the_answers_stay_closed_while_another_process_runs_a_model(self):
        with runner.answers_offline():
            with self.assertRaisesRegex(RuntimeError, "another runner"):
                runner.open_answers()
        self.assertEqual(self.answers.stat().st_mode & 0o777, 0o700)

    def test_the_1_15_rule_of_this_phase_compares_with_the_approved_prices(self):
        profile = common.profile("claude")
        self.assertEqual({a: runner.phase_costs("measured", profile)[a] for a in ("1", "3")}, {"1": 1.99, "3": 4.70})
        self.assertEqual(runner.PHASES["measured"]["cap"], 410.0)
        self.assertEqual({a: runner.phase_costs("pilot", profile)[a] for a in ("1", "3")}, {"1": 1.5, "3": 3.0})

    def test_a_run_cannot_read_the_live_folder(self):
        home = self.tmp / "home"
        live, project = home / ".local/share/assistant-review-benchmark/live", home / ".local/share/review-ws/abc/project"
        live.mkdir(parents=True)
        project.mkdir(parents=True)
        denied = runner.deny_read_paths(home=home, keep=[project.parent], temp_root=self.tmp / "none")
        self.assertTrue(any(live.is_relative_to(path) for path in denied))

    def test_the_simulated_chance_matches_the_plans_table(self):
        sizes = [2, 1, 1, 4, 2, 1, 1, 1]
        for points, planned in ((0, 0.02), (20, 0.36), (37, 0.86)):
            gained, chance = score.chance_of_clear_answer(0.5, points, sizes, simulations=600)
            self.assertAlmostEqual(gained, points, delta=0.5)
            self.assertAlmostEqual(chance, planned, delta=0.08)
        self.assertAlmostEqual(score.chance_of_clear_answer(0.73, 29, sizes, simulations=10)[0], 18, delta=1.5)

    def test_two_of_three_leaves_each_reviewer_out_in_turn(self):
        runs = [{"reviewer_flags": [True, False, False]}, {"reviewer_flags": [True, True, False]}, {"reviewer_flags": [False] * 3}]
        self.assertAlmostEqual(score.two_of_three(runs), (2 / 3 + 1 + 0) / 3)


if __name__ == "__main__":
    unittest.main(verbosity=1)
