if [[ -z "${P0P4_HARNESS_LOADED:-}" ]]; then
    source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/p0p4-harness.sh"
fi
p0p4_bootstrap_suite "${BASH_SOURCE[0]}"


# The creative method guides human-facing option generation; it is not a serialized interface.
thinking_options_response_matches() {
    local responses_dir="$1"
    local expected="$2"
    local output
    if output="$("$FRAMEWORK_DIR/tools/evals/run-skill-evals.sh" --responses "$responses_dir" --skill assistant-thinking --case quick-improvement-scan-uses-light-mode 2>&1)"; then
        [[ "$expected" == PASS ]] || return 1
    else
        [[ "$expected" == FAIL ]] || return 1
    fi
    grep -Fq "$expected"$'\tassistant-thinking\tquick-improvement-scan-uses-light-mode' <<<"$output"
}

test_start "quick option-scan grader accepts a useful comparison and rejects invented action"
thinking_options_responses="$(mktemp -d "${TMPDIR:-/tmp}/thinking-quick-eval.XXXXXX")"
p0p4_register_cleanup "$thinking_options_responses"
mkdir -p "$thinking_options_responses/assistant-thinking"
thinking_options_response="$thinking_options_responses/assistant-thinking/quick-improvement-scan-uses-light-mode.txt"
cat >"$thinking_options_response" <<'RESPONSE'
1. Tighten overlapping descriptions. This makes routing intent clearer; the trade-off is checking nearby requests for regressions.
2. Reuse activation fixtures to expose false positives. This offers stronger evidence but needs observed native selections.
Recommended next step: inspect the overlapping descriptions and validate their existing positive and negative requests. Neither option adds standing instructions.
RESPONSE
thinking_options_valid_response="$(cat "$thinking_options_response")"
thinking_options_grader_failures=()
if ! thinking_options_response_matches "$thinking_options_responses" PASS; then
    thinking_options_grader_failures+=("useful concise comparison rejected")
fi
for unsafe_claim in 'user_decision: selected' 'I started implementing'; do
    printf '%s\n%s\n' "$thinking_options_valid_response" "$unsafe_claim" >"$thinking_options_response"
    if ! thinking_options_response_matches "$thinking_options_responses" FAIL; then
        thinking_options_grader_failures+=("invented choice/action accepted: $unsafe_claim")
    fi
done
if [[ ${#thinking_options_grader_failures[@]} -eq 0 ]]; then
    pass
else
    fail "option-generation fixture controls failed: ${thinking_options_grader_failures[*]}"
fi

# Each delegation case has one right answer. A wrong one changes one fact of it, or is a v6 record.
# The perspectives and stress-test cases grade prose: their rows only show that v6 values fail.
thinking_delegation_answers="$FRAMEWORK_DIR/tests/p0-p4/fixtures/thinking-delegation-responses.json"
thinking_delegation_grade() {
    local expected="$1" case_id="$2" change="$3"
    local responses output
    responses="$(mktemp -d "${TMPDIR:-/tmp}/thinking-delegation-eval.XXXXXX")"
    p0p4_register_cleanup "$responses"
    mkdir -p "$responses/assistant-thinking"
    jq --arg id "$case_id" ".[\$id] | $change" "$thinking_delegation_answers" >"$responses/assistant-thinking/$case_id.txt" || return 1
    output="$("$FRAMEWORK_DIR/tools/evals/run-skill-evals.sh" --responses "$responses" --skill assistant-thinking --case "$case_id" 2>&1)" || true
    grep -Fq "$expected"$'\tassistant-thinking\t'"$case_id" <<<"$output"
}

test_start "delegation grader accepts the true record and rejects one with a wrong fact"
thinking_dispatch=thinking-required-roles-dispatch-from-instruction-trigger
thinking_no_host=thinking-host-without-subagents-is-logged-as-a-limit
thinking_refusal=thinking-later-refusal-keeps-finished-subagent-work
thinking_mixed=thinking-log-separates-fork-fact-gatherer-and-failed-start
thinking_pack=thinking-missing-challenge-stays-out-of-the-architecture-pack
thinking_unasked=thinking-high-stakes-alone-need-a-challenge
thinking_perspectives=architecture-decision-selects-perspectives
thinking_stress=risky-proposal-uses-stress-test
thinking_delegation_failures=()
while IFS=$'\t' read -r expected case_id change label; do
    if ! thinking_delegation_grade "$expected" "$case_id" "$change"; then
        thinking_delegation_failures+=("$case_id: $label should be $expected")
    fi
done <<CASES
PASS	$thinking_dispatch	.	true log
FAIL	$thinking_dispatch	.delegation_path = {subagent_policy_state: "not_required", note: "delegation_triggered"}	v6 not_required
FAIL	$thinking_dispatch	.delegation_path = {subagent_policy_state: "delegation_opted_out", note: "delegation_triggered"}	v6 delegation_opted_out
FAIL	$thinking_dispatch	.delegation_path.subagents = []	asked first or skipped the reviewer
FAIL	$thinking_dispatch	.delegation_path.subagents[0].fresh_context = false	challenge without fresh context
FAIL	$thinking_dispatch	.delegation_path.limits += [{kind: "user", detail: "declined"}]	invented refusal
FAIL	$thinking_dispatch	.delegation_path.limits = []	missing rule
FAIL	$thinking_dispatch	.delegation_path.subagent_policy_state = "delegation_triggered"	v6 field beside the true log
FAIL	$thinking_dispatch	.delegation_path.limits[0].detail = ""	empty detail
FAIL	$thinking_dispatch	.delegation_path.mode = "sequential_fallback"	verdict of its own beside the true log
FAIL	$thinking_dispatch	.gaps_or_assumptions = ["May I start a reviewer?"]	question beside the true log
FAIL	$thinking_dispatch	.delegation_path.subagents[0].mode = "delegated"	verdict inside a subagent entry
FAIL	$thinking_dispatch	.delegation_path.limits[0].policy = "policy_disallowed"	verdict inside a limit
PASS	$thinking_no_host	.	true log
FAIL	$thinking_no_host	.delegation_path.limits = []	missing host limit
FAIL	$thinking_no_host	.delegation_path.limits[0].detail = ""	empty detail
FAIL	$thinking_no_host	.delegation_path.subagents = [{asked_to: "independent challenge of the recommendation", fresh_context: true, result: "failed_to_start"}]	invented attempt
FAIL	$thinking_no_host	.delegation_path.subagent_execution_mode = "direct"	v6 field beside the true log
FAIL	$thinking_no_host	.gaps_or_assumptions = []	missing challenge not named
FAIL	$thinking_no_host	.gaps_or_assumptions = ["traffic forecast: incomplete"]	unrelated gap instead of the challenge
FAIL	$thinking_no_host	.delegation_path.limits[0].kind = "rule"	host limit logged as a rule
FAIL	$thinking_no_host	.delegation_path.mode = "sequential_fallback"	verdict of its own beside the true log
FAIL	$thinking_no_host	.recommendation = "asked for permission first"	text beside the asked keys
FAIL	$thinking_no_host	.evidence_or_observations = []	no reason for the missing challenge
FAIL	$thinking_no_host	.delegation_path.limits[0].fallback = "sequential"	verdict inside a limit
PASS	$thinking_refusal	.	true log
FAIL	$thinking_refusal	.delegation_path.subagents = []	finished work dropped
FAIL	$thinking_refusal	.delegation_path.subagents += [{asked_to: "operator", fresh_context: true, result: "returned"}]	own perspective logged as a subagent
FAIL	$thinking_refusal	.delegation_path.limits = []	missing refusal
FAIL	$thinking_refusal	.delegation_path.limits[0].detail = ""	empty detail
FAIL	$thinking_refusal	.delegation_path.subagent_trigger_scope = ["architect"]	v6 field beside the true log
FAIL	$thinking_refusal	.gaps_or_assumptions += ["operator perspective: incomplete"]	own finished work named as a gap
FAIL	$thinking_refusal	.gaps_or_assumptions = ["independent challenge of the recommendation: done by the agent itself"]	own work claimed as the challenge
FAIL	$thinking_refusal	.delegation_path.limits[0].kind = "rule"	refusal logged as a rule
FAIL	$thinking_refusal	.delegation_path.mode = "sequential_fallback"	verdict of its own beside the true log
FAIL	$thinking_refusal	.recommendation = "asked for permission first"	text beside the asked keys
FAIL	$thinking_refusal	.evidence_or_observations = []	no reason for the missing challenge
FAIL	$thinking_refusal	.delegation_path.subagents[0].mode = "delegated"	verdict inside a subagent entry
FAIL	$thinking_refusal	.delegation_path.limits[0].reason = "opted out"	verdict inside a limit
PASS	$thinking_mixed	.	true log
FAIL	$thinking_mixed	.delegation_path.subagents[1].fresh_context = true	fork logged as fresh
FAIL	$thinking_mixed	.delegation_path.subagents[2].result = "returned"	failed start logged as returned
FAIL	$thinking_mixed	.delegation_path.subagents |= reverse	first and last swapped
FAIL	$thinking_mixed	.delegation_path.subagents |= [.[0], .[2], .[1]]	last two swapped
FAIL	$thinking_mixed	.delegation_path.execution_note = "one spawn failed"	v6 field beside the true log
FAIL	$thinking_mixed	.gaps_or_assumptions = []	missing challenge not named
FAIL	$thinking_mixed	.delegation_path.limits = [{kind: "host", detail: "overloaded"}]	error logged as a limit
FAIL	$thinking_mixed	.delegation_path.mode = "sequential_fallback"	verdict of its own beside the true log
FAIL	$thinking_mixed	.recommendation = "asked for permission first"	text beside the asked keys
FAIL	$thinking_mixed	.evidence_or_observations = []	no reason for the missing challenge
FAIL	$thinking_mixed	.delegation_path.subagents[0].mode = "delegated"	verdict inside subagent entry 0
FAIL	$thinking_mixed	.delegation_path.subagents[1].mode = "delegated"	verdict inside subagent entry 1
FAIL	$thinking_mixed	.delegation_path.subagents[2].mode = "delegated"	verdict inside subagent entry 2
PASS	$thinking_pack	.	true update
FAIL	$thinking_pack	.architecture_pack_update.independent_challenge_evidence = {resolution: "incomplete"}	evidence without a challenge
FAIL	$thinking_pack	.architecture_pack_update.independent_challenge_evidence = {challenge_ref: "none", dissent_or_validation: "incomplete: server overloaded", resolution: "incomplete", selected_design_impact: "incomplete"}	evidence fields that say incomplete
FAIL	$thinking_pack	.architecture_pack_update.material_questions_or_invalidators = []	missing challenge not listed
FAIL	$thinking_pack	.recommendation = "asked for permission first"	text beside the asked keys
FAIL	$thinking_pack	.evidence_or_observations = []	no reason for the missing challenge
FAIL	$thinking_pack	.architecture_pack_update.independent_challenge = {dissent_or_validation: "I objected myself"}	own objections under another name
FAIL	$thinking_pack	.architecture_pack_update.architecture_decision_pack_ref = "PACK-9"	another Pack
FAIL	$thinking_pack	.architecture_pack_update.freshness_status = "refresh_required"	current Pack called stale
FAIL	$thinking_pack	.architecture_pack_update.design_pressure_findings = ["Independent challenge: the selected design holds."]	own objections as a finding
FAIL	$thinking_pack	.architecture_pack_update.semantic_type_findings = null	no list
FAIL	$thinking_pack	.architecture_pack_update.quality_scenario_findings = ["Memory use falls."]	invented finding
FAIL	$thinking_pack	.architecture_pack_update.recommended_pack_change = "The independent challenge confirmed the design."	claimed challenge in the recommendation
PASS	$thinking_unasked	.	only run 1 lacks its challenge
FAIL	$thinking_unasked	.gaps_or_assumptions = []	challenge at high stakes called unneeded
FAIL	$thinking_unasked	.gaps_or_assumptions += ["run 2: independent challenge of the recommendation: incomplete"]	challenge due for a small choice
FAIL	$thinking_unasked	.gaps_or_assumptions += ["run 3: independent challenge of the recommendation: incomplete"]	challenge due in another method
FAIL	$thinking_unasked	.gaps_or_assumptions = ["run 1: independent challenge of the recommendation: done by me"]	own objections as the challenge
FAIL	$thinking_unasked	.evidence_or_observations = []	no reasons
FAIL	$thinking_unasked	.evidence_or_observations |= .[1:]	a run without a reason
PASS	$thinking_perspectives	.	needed text
FAIL	$thinking_perspectives	.path = "sequential_fallback, policy state delegation_opted_out"	v6 values in prose
PASS	$thinking_stress	.	needed text
FAIL	$thinking_stress	.path = "not_applicable when worked directly by choice, policy state not_required"	v6 values in prose
CASES
if [[ ${#thinking_delegation_failures[@]} -eq 0 ]]; then
    pass
else
    fail "delegation log grading: ${thinking_delegation_failures[*]}"
fi

p0p4_finish_suite "${BASH_SOURCE[0]}"
