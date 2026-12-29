# Rules for the lead: briefs and unfixed points

Only the agent that runs the review reads this file. Never pass it, or the places it
names that hold unfixed points, to a reviewer. What a discovery pass asks first is in
[review-briefs.md](review-briefs.md).

## What every brief leaves out

A brief gives the change, the original request, and the scope, evidence and checklists
that this skill's rules require. It leaves out the author's conclusions, the author's
own concerns or list of what to check, and any hint of which verdict is welcome. A
reviewer who gets the author's question tends to answer that question and miss the one
nobody asked. *Unfixed review points*, which are remarks that were not fixed and
decisions not to fix a finding, each with its reason, stay out as well. When the plan
file, the journal, a review record, the pull request description or a question or report
that a run posted in the issue holds them, give the reviewer that text without them, and
never write them in a commit message. The reason for a further round names what changed
or is unresolved, not what the author expects the reviewer to find. This covers plan
reviews and compact light reviews too.

A focus or scope comes from the request, the change and the triggered checklists, and
never limits where the reviewer may look. A concern that the user raised is part of the
request, so it stays in. A limit that the user decided by name goes in too, in the
user's words and named as the user's decision, also when they decided it in answer to a
finding: give only the limit, not the finding, its ID or its round. This is the one
exception to keeping unfixed points out. A re-review still gets the list of fixed
findings.

## Check each remark once

Before you leave a remark unfixed, put together the remarks about the same place and
check them against "Findings grouped by severity" in [the reviewer
role](roles/code-reviewer.md). One that is a must-fix or should-fix by it is handled as
a finding, whatever the reviewer called it, once you have confirmed it in the cited text
or code. If it doesn't hold, it stays a remark with what you found as the reason, and is
not a disputed finding. This check can raise a rating, never lower one. An open
question, a claim that the reviewer role keeps as an observation for lack of evidence
(until that evidence is found), a design point that the "Reporting Rule" in
[review-principles.md](review-principles.md) makes a nit or non-blocking, an existing
defect that the change neither touches nor affects, and a severity set, or a path or
topic left out, by the project's own review rules stay as they are; a project rule never
hides a security or data-loss problem or lowers its rating. If the user already decided
this limit by name, and it is not about security or data loss, cite that decision
instead of raising the remark.

A raised nit that already has a finding ID keeps it; any other raised remark gets its
own stable ID, `review_pass:<review_pass_id>:<id>` in a structured record. The record
gives the raised severity and a confidence based on the evidence. The remark belongs to
the pass that returned it, or to each of them when several did, and is no longer listed
with the unfixed remarks. That pass's matching coverage entry, if it was
`inspected_no_risk` or already `finding`, is then `finding` and lists the ID; a
report-only review then lists the problem with its findings. A blocked or incomplete
entry stays as it is, so the gap stays visible: put the raised problem in
`remaining_items` instead of the aggregated findings, and nowhere else in the result. An
audit or a sweep ends there: the problem is one of its confirmed findings.

When another batch replaces the incomplete one, check the problem again yourself in it.
Until then, keep it with its ID where the unfixed points are kept, count it there as an
unfixed remark, and leave it out of what a reviewer reads. If it still holds and no
reviewer returned it, fix it where you may or keep it a remaining item.

## Unfixed points between rounds

Keep the unfixed review points of every round or sweep, compact reviews included,
until the final report: in the task journal, in the plan file unless it is or will
be committed, or otherwise in notes outside the reviewed change and in any summary
of the session. Write "none" when a round or sweep left none. When those of an earlier
one are gone, tell the user in the report that they are unknown and that a decision not
to fix a finding may be among them; never report them as none. When a recorded number
shows that a decision not to fix a finding was lost, treat it as a disputed finding and
ask the user to settle it. Until then the result is not passed.

When the user settles a lost decision, write that down where the number stands, with the
date: it is no longer lost, and no later round, session or run asks about it again. The
result then follows the rule for a dispute that the user dismissed: a compact review may
pass, an exhaustive one may be `CLEAN`, and a structured review-fix keeps
`HAS_REMAINING_ITEMS` and names the settlement in `reason_unresolved`.
