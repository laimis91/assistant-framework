# Exhaustive Review

One review finds only part of what is wrong in a change. This mode repeats the
whole review on the same commit until a review finds nothing new, then gives one
report. Use it for a report-only review of code when the user or the run's setup
asks for all findings at once, for an exhaustive review, or to repeat until
nothing new is found. Asking for a careful or thorough review, or for every finding,
is not such a request. Any other audit still runs once. Skill files count as code:
every file in a skill's folder, such as `SKILL.md`, references, playbooks, contracts,
evals and prompts. Review-fix and reviews of documents, specs, plans, designs and
tickets never use it.

Load it before the first batch, together with [review-loop.md](review-loop.md) and
[review-batch.md](review-batch.md), which define the audit that each sweep runs.

## Sweeps

A **sweep** is one ordinary, complete audit of the whole change, from its own
entry to its own exit. An exhaustive review is several separate audits followed by
one report. The rules that limit an audit ("stops after its first started batch",
"one batch", "no second batch", "no replacement batch") apply inside each sweep and
do not stop the next one. Starting the next sweep is what the user asked for, so it
needs no further approval.

Every sweep is the same full review again. It runs every review perspective that the
size of the change calls for, and gives each perspective every scope item it applies
to; every item has at least one. Never divide the perspectives or the scope items
between sweeps: that is one review done in parts, and the last part finding nothing
new does not show that a full review would find nothing new.

Sweeps are not rounds. Each sweep:

- has its own batch id and snapshot id, and is dispatched as `round: 1`. The round 3
  rule and `additional_round_reason` do not apply to it;
- uses newly created reviewers that took no part in an earlier sweep. Their dispatch
  does not mention earlier sweeps, earlier findings or findings the caller supplied,
  and no id or name in it gives the number of the sweep.

## Before the first sweep

1. **Fix the commit.** Record the head commit (and the base) and review that commit
   in every sweep. Record the commit that the project's review rules are read from too, and
   use it in every sweep. New commits during the run do not invalidate either: keep reading the
   recorded commit, and say in the report that newer commits exist. When the change
   is not committed, the frozen content takes the commit's place; if it changes during
   the run, stop and report the search as not exhausted.
2. **List the scope items.** Every changed type is its own scope item, and so is
   every other changed or deleted file. Small related ones may share an item. One
   item never covers the whole change unless the change is that small. Each item then
   needs its own coverage status in every sweep.
3. **Check earlier findings,** when the caller supplies any, as described
   [below](#findings-from-an-earlier-run). Keep the commit that the earlier run reviewed,
   when the caller supplies it, for the [origin](#origin-of-findings-the-earlier-run-did-not-report)
   of new findings.

## Each sweep

Run the ordinary audit on all scope items. Add this to every reviewer's dispatch,
because reviewers do not load this file:

> Return a status for every scope item you were given. An item you inspected without
> finding a problem is `inspected_no_risk`, not `not_applicable`. If you found defects
> but could not inspect every item, return `DONE_WITH_CONCERNS` with those findings and
> mark each item you did not reach `blocked`. Never mark an item as inspected when you
> did not inspect it, and never drop a finding because your coverage is incomplete.

In a compact light review there are no coverage entries: tell the reviewer to leave
the items it did not reach out of `reviewed_scope` instead. Coverage is complete when
`reviewed_scope` names every scope item.

A sweep with any item not covered is incomplete. Keep its findings.

After the sweep, check each remark once as [brief-rules.md](brief-rules.md#check-each-remark-once)
says. Then read the code behind every finding at file:line yourself, as the
confirmation step in [review-loop.md](review-loop.md) describes, without fixing
anything. Record each finding as:

- **confirmed:** the failure happens as described;
- **refuted:** with the code that shows it does not;
- **not confirmed:** with the fact that is missing.

An **open question**, as "Derived and overwritten output values" in
[review-principles.md](review-principles.md) defines it, is not a finding and gets none of
these states, also when a reviewer returned it as one. Every other finding keeps the three
states, also when it is unclear whether its input can occur.

Only confirmed findings count when you decide whether to stop, a remark that the lead
raised to a finding ([brief-rules.md](brief-rules.md)) included. A finding is **new**
when no finding confirmed before this sweep has the same place and the same failure.

Match every confirmed must-fix and should-fix finding of the sweep, one by one, to a
finding confirmed before this sweep. One without a match is new, also when an earlier
sweep mentioned it only as an Observation or as a remark inside another finding.

## When to stop

Stop after a sweep that has complete coverage and no new confirmed must-fix or
should-fix finding. The search is then **exhausted**.

- Run at least 2 sweeps, even when the first finds nothing.
- Start at most 5 sweeps, incomplete ones included. This is a cost limit; the user can
  set another. With a limit of 1, the search is not exhausted.
- An incomplete sweep never counts as finding nothing new. Run another one if the
  limit allows it.
- If you stop for any other reason (the limit, a reviewer that cannot be started, a
  budget), the search is **not exhausted**. Say so and give the reason.

## Findings from an earlier run

Check each supplied finding in the code at the recorded commit before the first
sweep. Give each one a state with file:line evidence: fixed, still open, broken again,
not confirmed, or not a defect.

- Still open and broken again count as already confirmed in this run, so a sweep that
  reports them again found nothing new.
- A finding marked fixed that a sweep then finds is reported as broken again, and it
  is new.
- A finding the user dismissed is reported as dismissed and does not count, as long as
  neither its code nor the code its failure depends on has changed since the commit it
  was dismissed at, which the caller supplies. If that code changed, or you cannot
  tell, check the finding like any other.
- A supplied finding that is an **open question**, as described [above](#each-sweep), gets
  none of these states. List it with the open questions and say that the earlier run
  reported it as a finding. It does not prevent `CLEAN`.

Reviewers never see this list. It is a status check, not a closure review: do not put
it in `previously_fixed`.

## Origin of findings the earlier run did not report

When the caller supplies the commit that the earlier run reviewed, give every confirmed
finding that matches none of the supplied findings its origin. Do it yourself after the last
sweep, by comparing that commit with the recorded one. Look for the same behaviour and the
same cause, also when the code moved or was renamed:

- **already there:** the same failure happens at the earlier commit;
- **came from the update:** the earlier commit handles the case correctly, or does not have
  this behaviour yet;
- **cannot tell:** you compared them, and the code does not settle it. Say what is missing.

Name the place at the earlier commit that shows it. An origin changes no severity, no state
and no stop rule, and does not say that the earlier run could have found the defect. Do not tell
reviewers that a commit was reviewed before, and give them no origin.

When the caller supplies findings without that commit, or it cannot be read, give no origin
and say once in the report why.

## One report

Sweep results stay internal. After the last sweep, give the user one merged report:

1. the result by name (`CLEAN` or `HAS_REMAINING_ITEMS`), whether the search was
   exhausted, the number of sweeps and the reviewed commit, and that newer commits
   exist when they do;
2. confirmed findings by severity, with the places of the same problem together, and the
   origin of those the earlier run did not report;
3. the state of every earlier finding;
4. findings refuted or not confirmed, each with its reason;
5. open questions, each with what would settle it;
6. every other reviewer remark, optional ones included, in one line with the reason it
   was not fixed, and once when several sweeps made it; when an earlier sweep's
   [unfixed points](brief-rules.md#unfixed-points-between-rounds) are gone, say so;
7. changed files that were not reviewed, if there are any.

The result is `CLEAN` only when none of these is true, and `HAS_REMAINING_ITEMS`
otherwise:

- a must-fix or should-fix finding is open or not confirmed;
- a must-fix or should-fix finding was refuted, or an earlier one was judged not a
  defect, and the user has not settled it yet, one known only from its number
  included;
- the search is not exhausted.

An open question alone does not prevent `CLEAN`.

Use "No material findings within the reviewed scope and available evidence" only when
none of them is true, whatever the last sweep returned. This decides the result of the
merged report: the rule in [review-loop.md](review-loop.md) that a dispute the user
dismissed keeps `HAS_REMAINING_ITEMS` is for review-fix runs. If the limit was reached
on a very large change, suggest splitting it.
