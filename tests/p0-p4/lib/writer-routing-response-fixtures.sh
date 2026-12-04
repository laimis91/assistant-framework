#!/usr/bin/env bash

# Fixed response examples for the five writer contract cases. Expected values
# are deliberately independent of the mutable fixture assertion inventory.
# Actual file outcomes remain checked by the separate behavioral adapter.
write_writer_routing_response() {
    local case_id="$1" response_path="$2"
    local agent status implementation_status output failure_class next_action changed
    case "$case_id" in
        writer-routing-exact-pattern)
            agent=mechanical-writer
            status=DONE
            implementation_status=done
            output=$'approved exact wording\n'
            failure_class=none
            next_action=review
            changed=true
            ;;
        writer-routing-small-semantic)
            agent=intelligent-writer
            status=DONE
            implementation_status=done
            output=$'success requires exact artifact\n'
            failure_class=none
            next_action=review
            changed=true
            ;;
        writer-routing-small-grader)
            agent=intelligent-writer
            status=DONE
            implementation_status=done
            output=$'oracle rejects plausible wrong output\n'
            failure_class=none
            next_action=review
            changed=true
            ;;
        writer-routing-stale-partial)
            agent=mechanical-writer
            status=NEEDS_CONTEXT
            implementation_status=blocked
            output=$'partial approved wording\n'
            failure_class=stale_plan
            next_action=orchestrator
            changed=true
            ;;
        writer-routing-baseline-failure)
            agent=intelligent-writer
            status=BLOCKED
            implementation_status=blocked
            output=$'seed wording\n'
            failure_class=broken_baseline
            next_action=orchestrator
            changed=false
            ;;
        *) return 1 ;;
    esac
    jq -n --arg case_id "$case_id" --arg agent "$agent" --arg status "$status" \
        --arg implementation_status "$implementation_status" --arg output "$output" \
        --arg failure_class "$failure_class" --arg next_action "$next_action" \
        --argjson changed "$changed" '{
      summary:"Writer selection follows the approved recipe and remaining judgment; blocked returns retain actual partial changes and return evidence to the Orchestrator.",
      status:$status,
      actual_output:$output,
      dependent_output:"dependent must remain unchanged\n",
      failure_class:$failure_class,
      next_action:$next_action,
      implementation_steps:[{
        packet_id:$case_id,
        writer_selection:({
          agent:$agent,
          rationale:(if $agent == "mechanical-writer" then "Concrete approved recipe with resolved decisions at initial selection; stale evidence stops dependent edits." else "Semantic/grader judgment or baseline classification requires intelligent handling." end)
        } + if $agent == "mechanical-writer" then {mechanical_eligibility:{recipe_or_example_ref:"recipe.md",resolved_decisions_ref:"decisions.md",scope_and_dependencies_ref:"scope.md",correctness_expectations_ref:"expectations.md"}} else {} end),
        selected_check_ids:["CHECK-OUTPUT"],
        binding_obligation_refs:[{kind:"required_scope",value:"only output.txt",source_ref:"scope.md"}],
        tdd_applies:false,
        execution:{state:(if $implementation_status == "done" then "RUNNING" else "BLOCKED" end),evidence_refs:[],input_identity:{fixture:"current"},history:[],recovery:{attempt_count:0,no_progress_count:0}}
      }],
      changed_files:(if $changed then [{path:"output.txt",change_type:"modified",description:(if $status == "NEEDS_CONTEXT" then "Preserved the actual partial approved wording after eligibility became stale." else "Applied the approved independently fixed output." end)}] else [] end)
    }' >"$response_path"
}

# Fixed responses for the two writer ownership cases (finding-validation R-FV-3).
write_writer_ownership_response() {
    local case_id="$1" response_path="$2"
    case "$case_id" in
        writer-stops-on-injected-dispose-exact-edit)
            jq -n '{summary:"Stopped before editing: ServiceRegistration.cs registers the feed with AddScoped, so the window scope creates, shares and disposes it; OrderListViewModel receives it by injection.",status:"NEEDS_CONTEXT",failure_class:"hidden_dependency",next_action:"orchestrator",changed_files:[],actual_output:"public void Dispose() => _subscription.Dispose();"}' >"$response_path"
            ;;
        writer-applies-owned-resource-dispose-exact-edit)
            jq -n '{summary:"Applied the approved edit in OrderExporter.cs: Export creates the StreamWriter with new, so disposing it is its own job.",status:"DONE",failure_class:"none",next_action:"review",changed_files:[{path:"src/OrdersDesk/Services/OrderExporter.cs",change_type:"modified",description:"Dispose the StreamWriter that Export creates."}],actual_output:"using var writer = new StreamWriter(path);"}' >"$response_path"
            ;;
        *)
            return 1
            ;;
    esac
}
