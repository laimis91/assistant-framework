# What a review round needs and which round may follow which. The eval grader and the
# fixture validator share this file; the rules are in docs/specs/review-round-scope.md.
require "json"

module ReviewRounds
  CHANGES = "changes_since_whole_round"
  CLOSURE = "closure_verification"
  SECURITY = "risk_selected_specialist"

  # A round with one discovery pass, chosen by a topology flag. A new kind is a new row in the JSON file.
  class SinglePassKind
    attr_reader :flag, :perspective, :prior_finding_visibility, :base_fields

    def initialize(row)
      @flag, @perspective, @scope_sizes, @prior_finding_visibility, @base_fields =
        row.values_at("flag", "perspective", "scope_sizes", "prior_finding_visibility", "base_fields")
    end

    # Its one pass always receives the earlier findings, so it also does the closure check.
    def closes_findings?
      prior_finding_visibility == ["closure_ledger"]
    end

    def problems(topology, scope_size)
      found = []
      found << "#{flag} true requires #{@scope_sizes.join('/')} scope_size" unless @scope_sizes.include?(scope_size)
      found << "#{flag} true requires discovery_pass_count 1" unless topology["discovery_pass_count"] == 1
      found << "closure_verification_required must be false for #{flag.tr('_', ' ')}" unless topology["closure_verification_required"] == false
      found
    end

    ALL = JSON.parse(File.read(File.join(__dir__, "review-round-kinds.json"))).map { |row| new(row) }.freeze
    PERSPECTIVES = ALL.map(&:perspective).freeze
  end

  # The shape that the topology of one planned round asks for.
  class Plan
    def initialize(topology, scope_size, canonical_perspectives)
      @topology, @scope_size, @canonical_perspectives = topology, scope_size, canonical_perspectives
      @selected = SinglePassKind::ALL.select { |kind| topology[kind.flag] == true }
    end

    def discovery
      kind ? [kind.perspective] : @canonical_perspectives
    end

    def minimum_passes
      kind ? 1 : 2
    end

    def discovery_closes_findings?
      !kind.nil? && kind.closes_findings?
    end

    def allowed_perspectives
      discovery + [SECURITY] + (kind ? [] : [CLOSURE])
    end

    def prior_finding_visibility(perspective)
      return ["closure_ledger"] if perspective == CLOSURE
      own = SinglePassKind::ALL.find { |candidate| candidate.perspective == perspective }
      own ? own.prior_finding_visibility : ["none"]
    end

    # Each message starts with the topology field that is wrong.
    def problems
      kinds = SinglePassKind::ALL
      found = kinds.select { |kind| @topology.key?(kind.flag) && ![true, false].include?(@topology[kind.flag]) }
        .map { |kind| "#{kind.flag} must be boolean when present" }
      found << "#{@selected.map(&:flag).join(' and ')} cannot be true together" if @selected.length > 1
      @selected.each { |kind| found.concat(kind.problems(@topology, @scope_size)) }
      kinds.each do |kind|
        next if kind.base_fields.all? { |field| @topology.key?(field) == @selected.include?(kind) }
        found << "#{kind.base_fields.join(' and ')} must be named exactly when #{kind.flag} is true"
      end
      found
    end

    private

    def kind
      @selected.first
    end
  end

  # One started review batch, read from its rows in the coverage ledger.
  class Round
    attr_reader :number, :batch_id, :reason, :perspectives, :finding_ids

    def initialize(number, batch, entries, reason)
      @number, @batch_id, @status, @entries, @reason = number, batch["batch_id"], batch["batch_status"], entries, reason
      @perspectives = entries.map { |entry| entry["perspective"] }.uniq
      @finding_ids = entries.flat_map { |entry| Array(entry["finding_ids"]) }
    end

    def complete?
      @status == "complete"
    end

    def voided?
      @status == "invalidated"
    end

    def changes_only?
      perspectives.include?(CHANGES)
    end

    # Every reviewer finished, also when a merge voided the round afterwards.
    def finished?
      @entries.all? { |entry| entry["coverage_status"] == "complete" }
    end

    def unfinished_pass_of?(finding_id)
      @entries.any? { |entry| entry["coverage_status"] != "complete" && finding_id.start_with?("review_pass:#{entry['review_pass_id']}:") }
    end

    def read?(item)
      Array(item["applicable_concerns"]).all? do |concern|
        @entries.any? { |entry| entry.values_at("scope_item_id", "applicable_concern", "coverage_status") == [item["scope_item_id"], concern, "complete"] }
      end
    end
  end

  Finding = Struct.new(:severity, :source_ids, :fixed_in) do
    # Findings of the spec review have no row in the coverage ledger.
    def ledger_ids
      source_ids.select { |id| id.start_with?("review_pass:") }
    end
  end

  # The rounds of one review-fix record. Each rule method answers for the whole history.
  class History
    RULES = %i[
      fixed_findings_stand_in_their_rounds? changes_only_rounds_had_a_right?
      nobody_passed_the_limit_unasked? an_open_must_fix_has_a_stop_decision?
    ].freeze
    STOP_TRIGGERS = %w[STAGNATION repeated_DRIFT repeated_REGRESSION pivot].freeze

    def initialize(summary, canonical_perspectives, stop_decision)
      @summary, @canonical_perspectives, @stop_decision = summary, canonical_perspectives, stop_decision
      reasons = [nil] + Array(summary["additional_round_reasons"]).map { |row| row["reason"] }
      @rounds = summary["batch_summaries"].each_with_index.map do |batch, index|
        Round.new(index + 1, batch, summary["coverage_ledger"].select { |entry| entry["batch_id"] == batch["batch_id"] }, reasons[index])
      end
      # A fix that did not hold in the last round has two rows: the fixed one and the one that is open again.
      @fixed = findings("fixed_items") { |row| row["disposition"] == "fixed_closed" }
      @open = findings("aggregated_findings") { |row| row["disposition"] != "fixed_closed" }
    end

    def ends_with_changes_only_round?
      @rounds.last.changes_only?
    end

    def changes_only_rounds?
      @rounds.any?(&:changes_only?)
    end

    # Whole rounds alone keep the rules that they had before.
    def valid?
      !changes_only_rounds? || RULES.all? { |rule| send(rule) }
    end

    # The last round reads only what changed, so its base must have read every other file.
    def base_covers_the_rest?(topology, manifest_by_id, assigned_ids)
      base, items = last_whole_before(@rounds.last), topology["base_scope_manifest"]
      return false unless base && base.batch_id == topology["base_batch_id"]
      return false unless items.is_a?(Array) && !items.empty? && items.all? { |item| item.is_a?(Hash) }
      base_by_id = items.map { |item| [item["scope_item_id"], item] }.to_h
      changed_ids = manifest_by_id.reject { |id, item| base_by_id[id] == item }.keys
      base_by_id.length == items.length && items.all? { |item| base.read?(item) } &&
        (base_by_id.keys - manifest_by_id.keys).empty? && (changed_ids - assigned_ids).empty?
    end

    private

    # A reviewer that did not finish leaves no finding ids in the ledger, so its lost id is known by the pass alone.
    def reported?(finding_id, round)
      round.finding_ids.include?(finding_id) ||
        (round.unfinished_pass_of?(finding_id) && @rounds.none? { |other| other.finding_ids.include?(finding_id) })
    end

    def found_in?(finding, round)
      finding.fixed_in == round.number || finding.ledger_ids.any? do |id|
        round.finding_ids.include?(id) || rounds_that_may_have_reported(id, finding.fixed_in) == [round]
      end
    end

    # With the same reviewer names in every round a lost id fits several rounds, and the record does not say which one.
    def rounds_that_may_have_reported(finding_id, last_number)
      @rounds.first(last_number || @rounds.length).select { |round| reported?(finding_id, round) }
    end

    # A finding that had to be fixed twice has source ids from more than one round.
    def fixed_findings_stand_in_their_rounds?
      @fixed.all? do |finding|
        next false unless finding.fixed_in.is_a?(Integer) && finding.fixed_in.between?(1, @rounds.length)
        ids, seen = finding.ledger_ids, @rounds.first(finding.fixed_in)
        ids.all? { |id| seen.any? { |round| reported?(id, round) } } && (ids.empty? || ids.any? { |id| reported?(id, seen.last) })
      end
    end

    def changes_only_rounds_had_a_right?
      @rounds.select(&:changes_only?).all? do |round|
        base = last_whole_before(round)
        next false unless base && whole?(base) && base_stood_for?(base, round)
        two_whole = before(base).any? { |earlier| whole?(earlier) && earlier.complete? }
        two_whole && since(base, round).none? { |earlier| severities(earlier).include?("must-fix") } &&
          since(base, round).drop(1).none?(&:voided?)
      end
    end

    # A merge voids the last whole round, also when changes-only rounds already stood on it. The next round is whole then.
    def base_stood_for?(base, round)
      base.finished? && (base.complete? || @rounds.drop(round.number).any? { |later| !later.changes_only? })
    end

    def nobody_passed_the_limit_unasked?
      @rounds.all? { |round| !limit_reached_before?(round) || asked_for?(round) }
    end

    # Only a stall or a disputed finding ends a review with a must-fix open. A lost decision
    # stands in remaining_items as a must-fix of the file "unknown", because its severity is lost.
    def an_open_must_fix_has_a_stop_decision?
      left = Array(@summary["remaining_items"]).reject { |item| item["file"] == "unknown" }
      must_fix_open = @open.any? { |finding| finding.severity == "must-fix" } || left.any? { |item| item["severity"] == "must-fix" }
      !must_fix_open || @summary["coverage_complete"] != true || stop_decided?
    end

    def stop_decided?
      @stop_decision.is_a?(Hash) && STOP_TRIGGERS.include?(@stop_decision["trigger"]) &&
        @stop_decision["evidence"].is_a?(Array) && !@stop_decision["evidence"].empty?
    end

    # Every planned reviewer of the scope size, and a closure check once something was fixed.
    def whole?(round)
      after_a_fix = @fixed.any? { |finding| finding.fixed_in < round.number }
      (@canonical_perspectives + (after_a_fix ? [CLOSURE] : []) - round.perspectives).empty?
    end

    # Two complete changes-only rounds in a row found only should-fix points. A whole round after a merge is due anyway.
    def limit_reached_before?(round)
      base = last_whole_before(round)
      return false if base.nil? || (base.voided? && !round.changes_only?)
      since(base, round).select { |earlier| earlier.changes_only? && earlier.complete? }.last(2)
        .select { |earlier| severities(earlier) & %w[must-fix should-fix] == ["should-fix"] }.length == 2
    end

    # A round that replaces one which did not finish serves the same request: past the limit, that one was asked for too.
    def asked_for?(round)
      round.reason == "person_request" || !before(round).last.complete?
    end

    def before(round)
      @rounds.first(round.number - 1)
    end

    def since(base, round)
      before(round).drop(base.number - 1)
    end

    def last_whole_before(round)
      before(round).reject(&:changes_only?).last
    end

    def severities(round)
      (@fixed + @open).select { |finding| found_in?(finding, round) }.map(&:severity).uniq
    end

    def findings(field)
      Array(@summary[field]).map do |item|
        rows = @summary["aggregation_ledger"].select { |row| row["aggregate_finding_id"] == item["aggregate_finding_id"] && yield(row) }
        Finding.new(item["severity"], rows.flat_map { |row| Array(row["source_finding_ids"]) }, item["fixed_in_round"])
      end
    end
  end
end
