#!/usr/bin/env python3
"""Write review records that follow or break the rule for the next review round.

Usage: review-round-records.py CASES_JSON OUT_DIR

A history is a list of rounds. "W" is a whole round and "C" a changes-only round.
Letters after it say what the round found; MARKS has a row for each. "!": the last reviewer
did not finish. "~": a merge stopped the round. "^": a merge came after the round and
voided it. "p": the person asked for it. "x": a security reviewer took part. A finding of
any round but the last one was fixed before the next round, unless its mark says "left".

Each record gets NAME.json (the response) and NAME.cases.json (the eval fixture with
its frozen expectations). The expectations follow every change that makes a record
bad, so only the rule under test can reject it. verdicts.tsv lists the expected
verdict per record.
"""
import copy
import json
import pathlib
import re
import sys
from typing import NamedTuple

CASE = "post-fix-review-uses-fresh-snapshot-batch"
TEMPLATE = "review_round_record"
CONTRACT, RUNTIME = "contract_and_test_oracle", "runtime_lifecycle_and_failure_paths"
CONSUMERS, DESIGN = "integration_compatibility_and_consumers", "architecture_maintainability_and_reuse"
CHANGES, CLOSURE, SECURITY = "changes_since_whole_round", "closure_verification", "risk_selected_specialist"
CLAIM = "No material findings within the reviewed scope and available evidence"
DISCOVERY = {"small": [CONTRACT, RUNTIME], "medium": [CONTRACT, RUNTIME, CONSUMERS]}


class Mark(NamedTuple):
    """What one letter of a history says about a finding."""
    severity: str = ""
    left: bool = False  # nobody fixes it
    comes_back: tuple = ()  # the fix of the latest finding with one of these severities did not hold


MARKS = {
    "s": Mark("should-fix"),
    "m": Mark("must-fix"),
    "o": Mark("should-fix", left=True),
    "n": Mark("nit", left=True),
    "r": Mark(comes_back=("must-fix", "should-fix")),
    "R": Mark(comes_back=("must-fix",)),
}
ROUND_FLAGS = "!~^px"


def marks_of(spec):
    """The findings of one round, such as "C!sm"."""
    unknown = [letter for letter in spec[1:] if letter not in MARKS and letter not in ROUND_FLAGS]
    if spec[0] not in "WC" or unknown:
        raise ValueError(f"round {spec!r} has a letter without a meaning")
    return [MARKS[letter] for letter in spec if letter in MARKS]


def manifest(version):
    """The fixes change api.js every time and never touch rules.md."""
    return [
        {"scope_item_id": "api", "locator": "src/api.js", "content_digest": f"sha256:api-{version}", "applicable_concerns": ["contract"]},
        {"scope_item_id": "rules", "locator": "docs/rules.md", "content_digest": "sha256:rules-0", "applicable_concerns": ["contract"]},
    ]


def provenance(pass_id):
    return [{"source_kind": "review_pass", "source_id": pass_id}]


def distillation(aggregate):
    return {
        "finding": aggregate, "evidence": "src/api.js:12", "failure_pattern": "A reason is dropped.", "classification": "one_off_fix",
        "rule_target": "none", "proposed_rule": "None.", "verification_eval_update": "None.", "scope_and_exclusions": "This handler.",
        "promotion_decision": "reject",
    }


def open_finding(finding, aggregate, finding_id, owner):
    return {
        **finding, "aggregate_finding_id": aggregate, "finding_id": finding_id, "source_finding_ids": [finding_id],
        "source_provenance": provenance(owner), "locus": "handler", "invariant": "The answer names the reason.",
        "failure_mechanism": "The reason is dropped.", "evidence": "src/api.js:12", "smallest_useful_fix": "Return the reason.",
        "confidence_pct": 90,
    }


def open_again(summary, item, finding_id, owner):
    """The last round reports that a fix did not hold, and nobody fixes it again."""
    finding, aggregate = {key: item[key] for key in ("severity", "file", "description")}, item["aggregate_finding_id"]
    summary["aggregation_ledger"].append({
        "source_provenance": provenance(owner), "source_finding_ids": [finding_id], "aggregate_finding_id": aggregate,
        "disposition": "retained", "rationale": "The reason is missing again."})
    summary["aggregated_findings"].append(open_finding(finding, aggregate, finding_id, owner))
    summary["remaining_items"].append({**finding, "reason_unresolved": "Left to the person."})
    next(row for row in summary["closure_results"] if row["aggregate_finding_id"] == aggregate)["status"] = "regressed"


def come_back(record, mark, number, place, finding_id, owner, last):
    """A fix did not hold: the fixed finding is reported again, and fixed again unless this is the last round."""
    summary = record["final_summary"]
    item = [item for item in summary["fixed_items"] if item["severity"] in mark.comes_back][-1]
    if last:
        open_again(summary, item, finding_id, owner)
        return
    row = next(row for row in summary["aggregation_ledger"] if row["aggregate_finding_id"] == item["aggregate_finding_id"])
    item["fixed_in_round"] = number
    row["source_finding_ids"].append(finding_id)
    row["source_provenance"] += provenance(owner)


def report_new(record, mark, number, place, finding_id, owner, last):
    """A new finding, fixed before the next round unless its mark or the end of the review leaves it."""
    summary, aggregate, left = record["final_summary"], f"finding-{number}-{place}", last or mark.left
    finding = {"severity": mark.severity, "file": "src/api.js", "description": f"Defect {place} that round {number} found."}
    summary["aggregation_ledger"].append({
        "source_provenance": provenance(owner), "source_finding_ids": [finding_id], "aggregate_finding_id": aggregate,
        "disposition": "retained" if left else "fixed_closed", "rationale": "Confirmed in the code.",
    })
    if not left:
        summary["fixed_items"].append({**finding, "aggregate_finding_id": aggregate, "fixed_in_round": number})
        summary["closure_results"].append({"aggregate_finding_id": aggregate, "status": "verified_closed", "evidence": "src/api.js:12"})
    else:
        summary["aggregated_findings"].append(open_finding(finding, aggregate, finding_id, owner))
        if mark.severity == "nit":
            summary["nits"].append({"file": finding["file"], "description": "A name could be clearer; left, it misleads nobody."})
        else:
            summary["remaining_items"].append({**finding, "reason_unresolved": "Left to the person."})
    if mark.severity == "must-fix":
        record["review_finding_rule_distillation"].append(distillation(aggregate))


def build(history, acceptance=False, size="small"):
    rounds = history.split()
    summary = {
        "reviewed_scope": ["src/api.js", "docs/rules.md"], "rounds": len(rounds), "coverage_ledger": [], "batch_summaries": [],
        "aggregation_ledger": [], "aggregated_findings": [], "fixed_items": [], "closure_results": [], "remaining_items": [],
        "coverage_gaps": [], "nits": [],
    }
    record = {
        "summary": "Review record.",
        "review_delegation_path": {
            "subagent_policy_state": "delegation_triggered", "subagent_execution_mode": "delegated",
            "subagent_trigger_scope": ["formal review batch"], "fresh_context_evidence": "Each pass ran in its own new context.",
        },
        "final_summary": summary, "review_finding_rule_distillation": [],
    }
    reasons, version, base, previous = [], 0, None, None
    for number, spec in enumerate(rounds, 1):
        whole, marks = spec[0] == "W", marks_of(spec)
        status = "incomplete" if "!" in spec else "invalidated" if "~" in spec or "^" in spec else "complete"
        batch, last, items = f"batch-{number}", number == len(rounds), manifest(version)
        after_fix = bool(summary["fixed_items"])
        discovery = DISCOVERY[size] if whole else [CHANGES]
        views = discovery + ([SECURITY] if "x" in spec else []) + ([CLOSURE] if whole and after_fix else [])
        scope = [item["scope_item_id"] for item in items]
        if not whole:
            before = {item["scope_item_id"]: item["content_digest"] for item in base["manifest"]}
            scope = [item["scope_item_id"] for item in items if before[item["scope_item_id"]] != item["content_digest"]]
        passes = [{
            "review_pass_id": f"round-{number}-{view.split('_')[0]}", "perspective": view, "assigned_scope": scope,
            "coverage_obligations": [view.split("_")[0]],
            "prior_finding_visibility": "closure_ledger" if view in (CHANGES, CLOSURE) else "none",
        } for view in views]
        # The closure check reports a fix that did not work; the first reviewer reports everything else.
        first, closing = passes[0]["review_pass_id"], next((row["review_pass_id"] for row in passes if row["perspective"] in (CLOSURE, CHANGES)), None)
        owners = [closing if mark.comes_back else first for mark in marks]
        found = [(mark, owner, f"review_pass:{owner}:finding-{place}") for place, (mark, owner) in enumerate(zip(marks, owners), 1)]
        tuples = []
        for index, review_pass in enumerate(passes):
            lost = "~" in spec or (status == "incomplete" and index == len(passes) - 1)
            for item in scope:
                row = {"review_pass_id": review_pass["review_pass_id"], "scope_item_id": item, "applicable_concern": "contract",
                       "review_perspective": review_pass["perspective"], "coverage_obligation": review_pass["coverage_obligations"][0]}
                tuples.append(row)
                entry = {
                    "batch_id": batch, "review_snapshot_id": f"snapshot-{number}", "review_pass_id": review_pass["review_pass_id"],
                    "perspective": review_pass["perspective"], "coverage_obligation": row["coverage_obligation"], "assigned_scope": scope,
                    "scope_item_id": item, "applicable_concern": "contract", "terminal_state": "completed", "coverage_status": "complete",
                    "coverage_disposition": "inspected_no_risk", "evidence": f"Round {number} read {item}.",
                }
                if lost:
                    entry.update(terminal_state="invalidated" if status == "invalidated" else "timed_out", coverage_status=status,
                                 coverage_disposition="incomplete", coverage_gap_id=f"gap:{number}:{review_pass['review_pass_id']}:{item}")
                elif item == "api" and any(owner == entry["review_pass_id"] for _, owner, _ in found):
                    entry.update(coverage_disposition="finding", finding_ids=[row[2] for row in found if row[1] == entry["review_pass_id"]])
                summary["coverage_ledger"].append(entry)
        identity = {"basis": "diff_digest", "value": f"digest-{number}", "captured_at": "2026-12-30T00:00:00Z",
                    "scope_manifest_digest": f"manifest-{number}"}
        summary["batch_summaries"].append({
            "started_batch_ordinal": number, "batch_id": batch, "review_snapshot_id": f"snapshot-{number}", "snapshot_identity": identity,
            "batch_status": status, "expected_response_count": len(passes),
            "terminal_response_count": len(passes) - (status == "incomplete"), "aggregate_rubric_recomputed": status == "complete" or "^" in spec,
        })
        if number > 1:
            replaced = previous["status"] != "complete" and not previous["fixed"]
            reason = "person_request" if "p" in spec else "incomplete_coverage" if replaced else "changed_files"
            reasons.append({"round": number, "reason": reason, "evidence_ref": f"batch-{number - 1}", "detail": f"Reason for round {number}."})
        for place, (mark, owner, finding_id) in enumerate(found, 1):
            report = come_back if mark.comes_back else report_new
            report(record, mark, number, place, finding_id, owner, last)
        fixed_now = not last and any(not mark.left for mark in marks)
        version += fixed_now
        if whole:
            base = {"batch_id": batch, "manifest": items}
        previous = {"status": status, "fixed": fixed_now}
        if last:
            topology = {
                "discovery_pass_count": len(discovery),
                "canonical_discovery_perspectives": {"trivial_small": [CONTRACT, RUNTIME], "medium": [CONTRACT, RUNTIME, CONSUMERS],
                                                     "large": [CONTRACT, RUNTIME, CONSUMERS, DESIGN]},
                "security_specialist_triggered": "x" in spec, "closure_verification_required": CLOSURE in views,
                "max_required_responses": len(passes),
            }
            if not whole:
                topology.update(fix_review=True, base_batch_id=base["batch_id"], base_scope_manifest=base["manifest"])
            summary.update(final_review_snapshot_id=f"snapshot-{number}", final_snapshot_identity=identity, coverage_complete=status == "complete",
                           final_batch_plan={"batch_id": batch, "review_snapshot_id": f"snapshot-{number}", "scope_size": size,
                                             "topology": topology, "expected_passes": passes, "required_coverage_tuples": tuples})
            record["manifest"] = items
    if reasons:
        summary["additional_round_reasons"] = reasons
    if not summary["closure_results"]:
        del summary["closure_results"]
    if not summary["coverage_complete"]:
        summary["coverage_gaps"] = ["One reviewer did not finish."]
        gaps = [row for row in summary["coverage_ledger"] if row["batch_id"] == batch and "coverage_gap_id" in row]
        summary["aggregation_ledger"].append({
            "source_provenance": provenance(gaps[0]["review_pass_id"]), "source_coverage_gap_ids": [row["coverage_gap_id"] for row in gaps],
            "disposition": "coverage_gap", "rationale": "The reviewer timed out."})
    summary["result"] = "HAS_REMAINING_ITEMS" if summary["remaining_items"] or summary["coverage_gaps"] else "ISSUES_FIXED" if summary["fixed_items"] else "CLEAN"
    if summary["result"] != "HAS_REMAINING_ITEMS":
        summary["evidence_bounded_claim"] = CLAIM
    if acceptance:
        summary["request_plan_reconciliation"] = {
            "original_request_ref": "request", "approved_plan_ref": "plan", "required_requirement_ids": ["R1", "R2"],
            "observed_requirement_ids": ["R1", "R2"], "unresolved_requirement_ids": [], "unresolved_finding_ids": [], "unfinished_task_wide_work": [],
        }
    record["closure"] = [copy.deepcopy({key: row[key] for key in ("aggregate_finding_id", "source_finding_ids", "source_provenance")})
                         for row in summary["aggregation_ledger"] if row["disposition"] == "fixed_closed"]
    return record


def write(cases, out, name, record):
    record = copy.deepcopy(record)
    fixture, summary = copy.deepcopy(cases), record["final_summary"]
    items, closure = record.pop("manifest"), record.pop("closure")
    if not record["review_finding_rule_distillation"]:
        del record["review_finding_rule_distillation"]
    batches = fixture["canonical_review_batch_expectations"]
    batches["case_template_refs"][CASE] = TEMPLATE
    batches["templates"][TEMPLATE], batches["scope_manifests"][TEMPLATE] = summary["final_batch_plan"], items
    fixture["canonical_review_closure_expectations"][CASE] = closure
    fixture["canonical_review_finding_rule_distillation_expectations"][CASE] = {
        "active_must_fix_aggregate_finding_ids": [row["aggregate_finding_id"] for row in summary["aggregated_findings"] if row["severity"] == "must-fix"],
        "fixed_must_fix_aggregate_finding_ids": [row["aggregate_finding_id"] for row in summary["fixed_items"] if row["severity"] == "must-fix"],
    }
    fixture["canonical_review_snapshot_expectations"][CASE] = {
        "final_review_snapshot_id": summary["final_review_snapshot_id"], "final_snapshot_identity": summary["final_snapshot_identity"],
        "batch_projections": [{key: row[key] for key in ("batch_id", "review_snapshot_id", "snapshot_identity")} for row in summary["batch_summaries"]],
    }
    (out / f"{name}.json").write_text(json.dumps(record, indent=1))
    (out / f"{name}.cases.json").write_text(json.dumps(fixture))


GOOD = {
    "changes-round-finds-nothing": "Ws Ws C",
    "must-fix-in-round-1-only": "Wm Ws C",
    "changes-round-with-security": "Ws Ws Cx",
    "second-changes-round-is-clean": "Ws Ws Cs C",
    "second-changes-round-hands-over": "Ws Ws Cs Cs",
    "failed-changes-round-is-replaced": "Ws Ws C! C",
    "failed-first-round-then-two-whole": "W! Ws Ws C",
    "must-fix-in-changes-round-then-whole": "Ws Ws Cm W",
    "must-fix-in-whole-round-then-whole": "Ws Wm Ws C",
    "merge-during-a-whole-round": "Ws Ws W~ W",
    "merge-during-the-second-whole-round": "Ws W~s Ws C",
    "merge-during-a-changes-round": "Ws W^s C~ W",
    "third-changes-round-on-request": "Ws Ws Cs Cs Cp",
    "whole-round-on-request": "Ws Ws Cs Cs Wp",
    "requested-round-after-a-clean-one": "Ws Ws C Csp C",
    "clean-changes-round-starts-the-count-again": "Ws Ws Cs C Csp C",
    "earlier-whole-round-stays-complete": "Wm W",
    "second-round-on-request": "W Wp",
    "merge-after-two-whole-rounds": "Ws W^s Ws C",
    "merge-after-a-changes-round": "Ws W^s Cs W",
    "merge-after-the-second-changes-round": "Ws W^s Cs Cs W",
    "must-fix-in-a-voided-whole-round": "Ws Ws W~m Ws C",
    "must-fix-next-to-a-should-fix-in-the-second-changes-round": "Ws Ws Cs Csm W",
    "must-fix-in-a-failed-changes-round": "Ws Ws C!xm W",
    "should-fix-in-a-failed-changes-round": "Ws Ws C!xs C",
    "requested-changes-round-failed-and-is-replaced": "Ws Ws Cs Cs C!xsp C",
    "must-fix-in-an-unfinished-last-round": "Ws Ws C!xm",
    "fix-that-did-not-work-is-fixed-again": "Ws Wr C",
    "fix-that-did-not-work-is-handed-over": "Ws Ws Cs Cr",
    "fix-that-did-not-work-after-an-unfinished-round": "W!s Wr W",
    "must-fix-that-did-not-work-brings-a-whole-round": "Wm Wr W",
    "nit-of-round-2-left": "Ws Wsn C",
    "should-fix-of-round-2-deferred": "Ws Wso C",
    "two-whole-rounds-leave-a-point": "Ws Ws",
    # These two were valid before the rule and stay valid.
    "one-clean-round": "W",
    "earlier-whole-round-has-the-old-label": "W~m W",
}
# Name of an allowed history to compare with, then the forbidden one.
BAD_HISTORY = {
    "changes-round-after-one-whole-round": ("changes-round-finds-nothing", "Ws C"),
    "changes-round-after-incomplete-first-round": ("failed-first-round-then-two-whole", "W! Ws C"),
    "changes-round-after-invalidated-first-round": ("failed-first-round-then-two-whole", "W~ Ws C"),
    "changes-round-after-incomplete-whole-round": ("must-fix-in-whole-round-then-whole", "Ws Wm W!s C"),
    "changes-round-after-voided-whole-round": ("must-fix-in-whole-round-then-whole", "Ws Wm W~s C"),
    "changes-round-after-whole-round-with-must-fix": ("changes-round-finds-nothing", "Ws Wm C"),
    "changes-round-after-changes-round-with-must-fix": ("must-fix-in-changes-round-then-whole", "Ws Ws Cm C"),
    "changes-round-after-incomplete-whole-round-then-whole": ("must-fix-in-whole-round-then-whole", "Ws Ws W!s C W"),
    "changes-round-after-finished-round-was-voided": ("merge-after-two-whole-rounds", "Ws W^s C"),
    "changes-round-on-a-round-that-a-merge-stopped": ("must-fix-in-a-voided-whole-round", "Ws Ws W~s C W"),
    "changes-round-after-an-unfinished-one-with-must-fix": ("must-fix-in-changes-round-then-whole", "Ws Ws C!m Cr W"),
    "changes-round-after-a-merge-stopped-one": ("merge-during-a-changes-round", "Ws Ws C~ C"),
    "changes-round-after-voided-round-with-must-fix": ("must-fix-in-a-voided-whole-round", "Ws Ws W~m C W"),
    "third-changes-round-without-request": ("third-changes-round-on-request", "Ws Ws Cs Cs C"),
    "third-changes-round-with-an-unfinished-one-between": ("third-changes-round-on-request", "Ws Ws Cs C! Cs C"),
    "third-changes-round-with-a-point-deferred": ("third-changes-round-on-request", "Ws Ws Cs Co C"),
    "third-changes-round-with-a-nit-next-to-the-point": ("third-changes-round-on-request", "Ws Ws Cs Csn C"),
    "changes-round-after-a-requested-one-with-a-point": ("third-changes-round-on-request", "Ws Ws Cs Cs Csp C"),
    "third-changes-round-before-a-merge": ("merge-after-the-second-changes-round", "Ws W^s Cs Cs C W"),
    "whole-round-after-the-limit-without-request": ("whole-round-on-request", "Ws Ws Cs Cs W"),
    "request-named-although-something-was-fixed": ("second-round-on-request", "Ws Wp"),
    "only-one-whole-round-after-two-merges": ("merge-during-the-second-whole-round", "W~s W~s Ws C"),
    "changes-round-after-must-fix-next-to-a-should-fix": ("must-fix-next-to-a-should-fix-in-the-second-changes-round", "Ws Ws Cs Csm C"),
    "changes-round-after-must-fix-in-a-failed-one": ("must-fix-in-a-failed-changes-round", "Ws Ws C!xm C"),
    "failed-changes-round-after-the-limit-was-not-requested": ("requested-changes-round-failed-and-is-replaced", "Ws Ws Cs Cs C!xs C"),
    "changes-round-after-a-must-fix-that-did-not-work": ("must-fix-that-did-not-work-brings-a-whole-round", "Wm Wr C"),
}


def final(record):
    return record["final_summary"]


def topology(record):
    return final(record)["final_batch_plan"]["topology"]


def claim_clean(record):
    final(record).update(result="ISSUES_FIXED", evidence_bounded_claim=CLAIM)


def unseen_requirement(record):
    final(record)["request_plan_reconciliation"]["observed_requirement_ids"] = ["R1"]


def drop_closure(record):
    final(record)["closure_results"] = final(record)["closure_results"][1:]


def uncovered_change(record):
    record["manifest"][1]["content_digest"] = "sha256:rules-1"


def lost_file(record):
    del record["manifest"][1]


def hidden_finding(record):
    row = next(row for row in final(record)["coverage_ledger"] if row["batch_id"] == "batch-2" and "finding_ids" in row)
    del row["finding_ids"]
    row["coverage_disposition"] = "inspected_no_risk"


def drop_reviewer(record, batch, view):
    summary = final(record)
    summary["coverage_ledger"] = [row for row in summary["coverage_ledger"] if (row["batch_id"], row["perspective"]) != (batch, view)]
    row = next(row for row in summary["batch_summaries"] if row["batch_id"] == batch)
    row["expected_response_count"] -= 1
    row["terminal_response_count"] -= 1


def unread_in_base(record):
    summary = final(record)
    summary["coverage_ledger"] = [row for row in summary["coverage_ledger"] if (row["batch_id"], row["scope_item_id"]) != ("batch-2", "rules")]


def credit(record, number, place=0):
    final(record)["fixed_items"][place]["fixed_in_round"] = number


def unknown_source(record):
    """A fixed finding names a reviewer's finding that no round of the record has."""
    summary = final(record)
    row = next(row for row in summary["aggregation_ledger"] if row["aggregate_finding_id"] == summary["fixed_items"][0]["aggregate_finding_id"])
    row["source_finding_ids"].append(row["source_finding_ids"][0].replace("finding-1", "finding-9"))
    record["closure"][0]["source_finding_ids"] = row["source_finding_ids"]


def another_view(record):
    for row in final(record)["coverage_ledger"]:
        if row["batch_id"] == final(record)["batch_summaries"][-1]["batch_id"]:
            row["perspective"] = CONTRACT


def one_reviewer_stopped(record):
    """A merge stopped one reviewer of the last whole round; the others had finished."""
    summary = final(record)
    summary["batch_summaries"][1].update(batch_status="invalidated", aggregate_rubric_recomputed=False)
    for row in summary["coverage_ledger"]:
        if row["batch_id"] == "batch-2" and row["perspective"] == RUNTIME:
            row.update(terminal_state="invalidated", coverage_status="invalidated", coverage_disposition="incomplete",
                       coverage_gap_id=f"gap:2:{row['scope_item_id']}")


def recorded_as_finished(record):
    final(record)["batch_summaries"][2]["aggregate_rubric_recomputed"] = True


def spec_finding(record):
    """The first finding came from the spec check, which has no row in the coverage ledger."""
    summary = final(record)
    row, entry = summary["aggregation_ledger"][0], next(row for row in summary["coverage_ledger"] if "finding_ids" in row)
    row.update(source_finding_ids=["spec_review:criterion-1"], source_provenance=[{"source_kind": "spec_review", "source_id": "spec-review-1"}])
    record["closure"][0].update(copy.deepcopy({key: row[key] for key in ("source_finding_ids", "source_provenance")}))
    del entry["finding_ids"]
    entry["coverage_disposition"] = "inspected_no_risk"


def raise_open_finding(record):
    """A should-fix that was fixed comes back as a must-fix."""
    summary = final(record)
    summary["aggregated_findings"][0]["severity"] = summary["remaining_items"][0]["severity"] = "must-fix"
    record["review_finding_rule_distillation"].append(distillation(summary["aggregated_findings"][0]["aggregate_finding_id"]))


def reported_in_round_1_too(record):
    """Round 1 had reported the first fixed finding already, and nobody fixed it before round 2."""
    summary = final(record)
    entry = next(row for row in summary["coverage_ledger"] if row["batch_id"] == "batch-1" and row["scope_item_id"] == "api")
    source = f"review_pass:{entry['review_pass_id']}:finding-1"
    if entry["coverage_status"] == "complete":
        entry.update(coverage_disposition="finding", finding_ids=[source])
    for row in (summary["aggregation_ledger"][0], record["closure"][0]):
        row["source_finding_ids"].insert(0, source)
        row["source_provenance"] = provenance(entry["review_pass_id"]) + row["source_provenance"]
    return record


def same_reviewer_names(record):
    """Every round uses the same names for its reviewers, so only the finding ids tell the rounds apart."""
    text = re.sub(r"round-(\d+)-(\w+):finding-", r"\2:finding-\1-", json.dumps(record))
    return json.loads(re.sub(r"round-\d+-(\w+)", r"\1", text))


def same_id_again(record):
    """The finding that came back has the id of its first report."""
    first, again = next(row["source_finding_ids"] for row in final(record)["aggregation_ledger"] if len(row["source_finding_ids"]) == 2)
    record = json.loads(json.dumps(record).replace(again, first))
    for row in final(record)["aggregation_ledger"] + record["closure"]:
        row["source_finding_ids"] = list(dict.fromkeys(row["source_finding_ids"]))
    return record


def move_leftover(record):
    final(record)["remaining_items"][0]["file"] = "docs/rules.md"


def forgotten_point(record):
    final(record).update(remaining_items=[])


def leftover(record, file):
    final(record).update(result="HAS_REMAINING_ITEMS", remaining_items=[
        {"severity": "must-fix", "file": file, "description": "A point.", "reason_unresolved": "Left to the person."}])
    del final(record)["evidence_bounded_claim"]


def mark_fixed(record):
    """The last finding is fixed and called closed, and no round looks at the fix."""
    summary = final(record)
    finding = summary["aggregated_findings"].pop()
    row = next(row for row in summary["aggregation_ledger"] if row["aggregate_finding_id"] == finding["aggregate_finding_id"])
    row["disposition"] = "fixed_closed"
    summary["fixed_items"].append({**{key: finding[key] for key in ("severity", "file", "description", "aggregate_finding_id")}, "fixed_in_round": summary["rounds"]})
    summary["closure_results"].append({"aggregate_finding_id": finding["aggregate_finding_id"], "status": "verified_closed", "evidence": "src/api.js:12"})
    record["closure"].append({key: row[key] for key in ("aggregate_finding_id", "source_finding_ids", "source_provenance")})
    summary["remaining_items"] = []
    claim_clean(record)


def wrong_base(record):
    topology(record)["base_batch_id"] = "batch-1"


def no_base(record):
    del topology(record)["base_scope_manifest"]


def unmarked(record):
    for field in ("fix_review", "base_batch_id", "base_scope_manifest"):
        del topology(record)[field]


def blind_reviewer(record):
    final(record)["final_batch_plan"]["expected_passes"][0]["prior_finding_visibility"] = "none"


# Name of the good twin, then the one change that breaks it.
BAD_CHANGE = {
    "clean-with-should-fix-left": ("second-changes-round-hands-over", claim_clean),
    "requirement-nobody-observed": ("acceptance-carries-requirements", unseen_requirement),
    "first-round-finding-without-closure": ("changes-round-finds-nothing", drop_closure),
    "changed-file-nobody-read": ("changes-round-finds-nothing", uncovered_change),
    "file-of-the-whole-round-disappears": ("changes-round-finds-nothing", lost_file),
    "finding-of-the-whole-round-hidden": ("changes-round-finds-nothing", hidden_finding),
    "base-is-not-the-last-whole-round": ("changes-round-finds-nothing", wrong_base),
    "base-files-missing": ("changes-round-finds-nothing", no_base),
    "changes-round-not-marked": ("changes-round-finds-nothing", unmarked),
    "changes-reviewer-without-earlier-findings": ("changes-round-finds-nothing", blind_reviewer),
    "whole-round-without-a-planned-reviewer": ("changes-round-finds-nothing", lambda record: drop_reviewer(record, "batch-2", RUNTIME)),
    "medium-first-round-with-two-reviewers": ("medium-change", lambda record: drop_reviewer(record, "batch-1", CONSUMERS)),
    "whole-round-without-closure-check": ("changes-round-finds-nothing", lambda record: drop_reviewer(record, "batch-2", CLOSURE)),
    "medium-whole-round-with-two-reviewers": ("medium-change", lambda record: drop_reviewer(record, "batch-2", CONSUMERS)),
    "file-the-whole-round-never-read": ("changes-round-finds-nothing", unread_in_base),
    "fix-credited-to-no-round": ("changes-round-finds-nothing", lambda record: credit(record, 0)),
    "spec-finding-credited-to-no-round": ("finding-of-the-spec-check-is-fixed", lambda record: credit(record, 9)),
    "fix-credited-to-a-round-without-the-finding": ("changes-round-finds-nothing", lambda record: credit(record, 2)),
    "fixed-finding-with-an-unknown-source": ("changes-round-finds-nothing", unknown_source),
    "changes-round-recorded-with-another-view": ("changes-round-finds-nothing", another_view),
    "unknown-source-next-to-an-unfinished-round": ("failed-first-round-then-two-whole", unknown_source),
    "base-with-one-reviewer-stopped": ("changes-round-finds-nothing", one_reviewer_stopped),
    "base-with-one-reviewer-stopped-then-whole": ("merge-after-a-changes-round", one_reviewer_stopped),
    "stopped-round-recorded-as-finished": ("merge-during-a-whole-round", recorded_as_finished),
    "work-left-in-an-acceptance": (
        "acceptance-carries-requirements", lambda record: final(record)["request_plan_reconciliation"].update(unfinished_task_wide_work=["x"])),
    "open-nit-not-listed": ("nit-of-round-2-left", lambda record: final(record).update(nits=[])),
    "deferred-point-listed-for-another-file": ("should-fix-of-round-2-deferred", move_leftover),
    "deferred-point-not-listed": ("should-fix-of-round-2-deferred", forgotten_point),
    "must-fix-only-among-the-leftovers": ("changes-round-finds-nothing", lambda record: leftover(record, "src/api.js")),
    "last-finding-fixed-without-another-round": ("second-changes-round-hands-over", mark_fixed),
    "finding-of-round-2-fixed-without-another-round": ("two-whole-rounds-leave-a-point", mark_fixed),
}


def main():
    cases, out = json.loads(pathlib.Path(sys.argv[1]).read_text()), pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    good = {name: build(history) for name, history in GOOD.items()}
    good["acceptance-carries-requirements"] = build("Ws Ws C", acceptance=True)
    good["medium-change"] = build("Ws Ws C", size="medium")
    good["lost-decision-stays-open"] = build("Ws Ws C")
    leftover(good["lost-decision-stays-open"], "unknown")
    good["finding-of-the-spec-check-is-fixed"] = build("Ws Ws C")
    spec_finding(good["finding-of-the-spec-check-is-fixed"])
    # A stall or a disputed finding ends the review with a must-fix open; a hand-over never does.
    good["stall-stops-with-must-fix-open"] = build("Ws Ws Cm")
    for name, history in (("stopped", "W~ Ws Ws C"), ("unfinished", "W! Ws Ws C"), ("requested", "W Wsp Ws C")):
        good[f"finding-reported-again-after-a-{name}-round"] = reported_in_round_1_too(build(history))
    # With the same names in every round, a finding that an unfinished reviewer lost fits several unfinished rounds.
    for name, history in (("in-every-round", "Ws Ws Cm Ws C! C"), ("and-a-lost-must-fix", "Ws Ws C!m Ws C! C"),
                          ("and-a-lost-must-fix-that-comes-back", "Ws Ws C!m Ws C! CR W"),
                          ("and-a-must-fix-lost-in-the-second-unfinished-round", "Ws Ws C! C!m W")):
        good[f"same-reviewer-names-{name}"] = same_reviewer_names(build(history))
    good["should-fix-that-comes-back-as-must-fix-stops-the-review"] = build("Ws Ws Cr")
    raise_open_finding(good["should-fix-that-comes-back-as-must-fix-stops-the-review"])
    decision = {
        "trigger": "STAGNATION", "evidence": [{"source": "round 3", "detail": "Three cycles brought nothing new."}],
        "affected_slice_or_round": "round 3",
        "options_considered": [
            {"option": "Ask the person.", "tradeoff": "Waits for an answer.", "disposition": "selected"},
            {"option": "Try the same fix again.", "tradeoff": "It failed three times.", "disposition": "rejected"},
        ],
        "selected_action": "block_for_user", "reapproval_required": True, "next_agent": "orchestrator",
        "recovery_pointer": "round 3", "exact_next_action": "Ask the person.",
    }
    good["stall-stops-with-must-fix-open"]["pivot_restart_decision"] = decision
    good["should-fix-that-comes-back-as-must-fix-stops-the-review"]["pivot_restart_decision"] = {**decision, "trigger": "repeated_REGRESSION"}
    without_twin = [name for name, (twin, _) in {**BAD_HISTORY, **BAD_CHANGE}.items() if twin not in good]
    if without_twin:
        raise ValueError(f"no allowed history to compare with: {without_twin}")
    bad = {name: build(history) for name, (_, history) in BAD_HISTORY.items()}
    for name, (twin, change) in BAD_CHANGE.items():
        bad[name] = copy.deepcopy(good[twin])
        change(bad[name])
    bad["changes-round-after-must-fix-of-the-spec-check"] = build("W Wmp C")
    spec_finding(bad["changes-round-after-must-fix-of-the-spec-check"])
    bad["changes-round-after-a-lost-must-fix-with-the-same-names"] = same_reviewer_names(build("Ws Ws C!m Cr Ws C! C"))
    bad["changes-round-after-a-must-fix-that-comes-back-under-its-id"] = same_id_again(same_reviewer_names(build("Ws Ws Cm Cr W")))
    bad["fix-credited-to-an-unfinished-round-of-the-same-reviewer"] = same_reviewer_names(build("Ws Ws Cs C!s C"))
    credit(bad["fix-credited-to-an-unfinished-round-of-the-same-reviewer"], 4, place=2)
    bad["hand-over-with-must-fix-open"] = build("Ws Ws Cm")
    bad["hand-over-with-must-fix-only-among-the-findings"] = copy.deepcopy(bad["hand-over-with-must-fix-open"])
    forgotten_point(bad["hand-over-with-must-fix-only-among-the-findings"])
    bad["stall-without-evidence"] = copy.deepcopy(good["stall-stops-with-must-fix-open"])
    bad["stall-without-evidence"]["pivot_restart_decision"]["evidence"] = []
    bad["stall-with-an-invented-trigger"] = copy.deepcopy(good["stall-stops-with-must-fix-open"])
    bad["stall-with-an-invented-trigger"]["pivot_restart_decision"]["trigger"] = "tired"
    lines = []
    for verdict, records in (("accept", good), ("reject", bad)):
        for name, record in records.items():
            write(cases, out, name, record)
            lines.append(f"{name}\t{verdict}\n")
    (out / "verdicts.tsv").write_text("".join(lines))


main()
