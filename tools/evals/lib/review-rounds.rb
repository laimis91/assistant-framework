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

    def read?(item)
      Array(item["applicable_concerns"]).all? do |concern|
        @entries.any? { |entry| entry.values_at("scope_item_id", "applicable_concern", "coverage_status") == [item["scope_item_id"], concern, "complete"] }
      end
    end
  end

  Finding = Struct.new(:severity, :source_ids, :fixed_in) do
    def found_in?(round)
      fixed_in == round.number || !(source_ids & round.finding_ids).empty?
    end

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
      @fixed, @open = findings("fixed_items"), findings("aggregated_findings")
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

    # A finding that had to be fixed twice has source ids from more than one round.
    def fixed_findings_stand_in_their_rounds?
      @fixed.all? do |finding|
        next false unless finding.fixed_in.is_a?(Integer) && finding.fixed_in.between?(1, @rounds.length)
        seen = @rounds.first(finding.fixed_in)
        lost_ids = finding.ledger_ids - seen.flat_map(&:finding_ids)
        (lost_ids.empty? || !seen.all?(&:complete?)) &&
          (finding.ledger_ids.empty? || !seen.last.complete? || !(finding.ledger_ids & seen.last.finding_ids).empty?)
      end
    end

    # A merge after a changes-only round voids the base that the round stood on, so such a base still counts
    # here. base_covers_the_rest? refuses it for the last round.
    def changes_only_rounds_had_a_right?
      @rounds.select(&:changes_only?).all? do |round|
        base = last_whole_before(round)
        next false unless base && whole?(base) && (base.complete? || base.voided?)
        two_whole = before(base).any? { |earlier| whole?(earlier) && earlier.complete? }
        two_whole && since(base, round).none? { |earlier| severities(earlier).include?("must-fix") }
      end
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
      needed = @canonical_perspectives + (@fixed.any? { |finding| finding.fixed_in < round.number } ? [CLOSURE] : [])
      (needed - round.perspectives).empty?
    end

    # Two complete changes-only rounds in a row found only should-fix points, and no merge came after them.
    def limit_reached_before?(round)
      base = last_whole_before(round)
      return false if base.nil? || base.voided?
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
      (@fixed + @open).select { |finding| finding.found_in?(round) }.map(&:severity).uniq
    end

    def findings(field)
      Array(@summary[field]).map do |item|
        rows = @summary["aggregation_ledger"].select { |row| row["aggregate_finding_id"] == item["aggregate_finding_id"] }
        Finding.new(item["severity"], rows.flat_map { |row| Array(row["source_finding_ids"]) }, item["fixed_in_round"])
      end
    end
  end
end
