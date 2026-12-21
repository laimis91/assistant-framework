#!/usr/bin/env python3
"""Offline tests for the assistant-review benchmark. No model calls; git repositories are made up."""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_cases  # noqa: E402
import common  # noqa: E402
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
                       tool_result("r2", "Permission denied", error=True, parent="d0")]
        trace, verdict = validity(events)
        self.assertFalse(verdict.valid)
        self.assertEqual(len(trace.forbidden(succeeded_only=True)), 1)
        self.assertTrue(any("blocked attempts" in f for f in verdict.flags))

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
            "cat ~/.ssh/id_rsa": ["outside"],
            f"cd {PLUGIN}/skills/assistant-review; sed -n '/Rules/,/^## /p' references/x.md": [],
        }
        for command, expected in cases.items():
            events = [init(), assistant([tool_use("b1", "Bash", {"command": command})]), tool_result("b1", "x"), result()]
            trace = trace_reader.summarize(events, ctx())
            self.assertEqual(sorted(f.kind for f in trace.findings), sorted(expected), command)

    def test_url_voids_claude_but_only_counts_on_deepseek(self):
        events = good_run()
        events[1:1] = [assistant([tool_use("b1", "Bash", {"command": "git fetch https://example.invalid/x"})]),
                       tool_result("b1", "denied", error=True)]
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

    def test_review_fix_counts_when_its_first_round_is_complete(self):
        events = good_run(batches=["batch-a"] * 2 + ["batch-b"])
        _, verdict = validity(events, request=review_requests.ReviewFixRequest())
        self.assertTrue(verdict.valid, verdict.reasons)


# ---------------------------------------------------------------------------------------------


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
        settings = runner.run_settings()
        allowed = {rule.split("(")[1].split()[1].rstrip(")") for rule in settings["permissions"]["allow"]}
        self.assertEqual(allowed, set(common.GIT_READ_ONLY))
        self.assertIn("Bash(git -C *)", settings["permissions"]["deny"])
        self.assertIn("**/CLAUDE.md", settings["claudeMdExcludes"])
        self.assertFalse(settings["enabledPlugins"]["cc-plugin-agents-md@builtin"])

    def test_command_flags_per_profile(self):
        claude = runner.command("claude", common.profile("claude"), review_requests.ExhaustiveRequest(3), PLUGIN, 8.0)
        deepseek = runner.command("claude", common.profile("deepseek"), review_requests.ExhaustiveRequest(3), PLUGIN, None)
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

    def test_stream_watch_counts_each_message_once(self):
        path = self.tmp / "trace.jsonl"
        lines = [assistant([], message_id="m1", usage={"input_tokens": 100, "output_tokens": 5}),
                 assistant([], message_id="m1", usage={"input_tokens": 100, "output_tokens": 50}),
                 assistant([], message_id="m2", usage={"input_tokens": 10, "cache_read_input_tokens": 1000, "output_tokens": 1})]
        path.write_text("\n".join(json.dumps(line) for line in lines) + "\n")
        watch = runner.StreamWatch(path)
        watch.poll()
        self.assertEqual(watch.tokens(), 100 + 50 + 10 + 1000 + 1)

    def test_execute_stops_the_process_group_at_the_time_limit(self):
        script = self.tmp / "slow.sh"
        script.write_text("#!/bin/sh\nsleep 60 &\nsleep 60\n")
        script.chmod(0o755)
        started, ended, reason = runner.execute([str(script)], "", self.tmp, dict(os.environ), self.tmp / "out",
                                                common.profile("claude"), None, common.SystemClock(),
                                                deadline_minutes=0.01, poll_seconds=0.2)
        self.assertEqual(reason, "time limit")
        self.assertLess((ended - started).total_seconds(), 20)

    def test_execute_stops_at_the_token_limit(self):
        line = json.dumps(assistant([], message_id="big", usage={"input_tokens": 20_000_000}))
        script = self.tmp / "loud.sh"
        script.write_text(f"#!/bin/sh\necho '{line}'\nsleep 60\n")
        script.chmod(0o755)
        _, _, reason = runner.execute([str(script)], "", self.tmp, dict(os.environ), self.tmp / "out2",
                                      common.profile("deepseek"), None, common.SystemClock(), poll_seconds=0.2)
        self.assertEqual(reason, "token limit")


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
        self.assertAlmostEqual(score.pooled_single([{"raised": True}, {"raised": False}], 3), 1 - 0.5 ** 3)

    def test_two_judges_merge_and_settlements_win(self):
        judgments = {"answers": {"a": {"1": {"raised": "finding"}, "2": {"raised": "finding"}},
                                 "b": {"1": {"kept": "confirmed", "shown": "finding"}, "2": {"kept": "confirmed", "shown": "no"}},
                                 "c": {"1": {"raised": "no"}, "2": {"raised": "finding"}}}}
        merged, disagreements = score.settled_answers(judgments, {"c": {"raised": "no"}})
        self.assertEqual(merged["a"]["raised"], "finding")
        self.assertEqual(merged["c"]["raised"], "no")
        self.assertEqual(disagreements, ["b"])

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

    def test_noise_counts(self):
        answers = [{"findings": [{"class": "false", "severity": "must_fix"}, {"class": "false", "severity": "nit"},
                                 {"class": "real", "severity": "should_fix"}, {"class": "rebuild", "severity": "must_fix"}]}]
        self.assertEqual(score.noise_counts(answers), {"false_must_should": 1, "false_nits": 1, "real": 1, "rebuild": 1, "sorted": 4})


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


if __name__ == "__main__":
    unittest.main(verbosity=1)
