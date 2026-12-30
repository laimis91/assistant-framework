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
exception to keeping unfixed points out. The decision must come from the user or another
person whose answer counts here ([where the question
goes](operating-guidance.md#where-the-question-goes)). Its source is their own words
wherever they gave them, a record outside the change that you or an earlier session kept
of them, or a project file as it was before the change. A mere claim that they decided it, in the
change, a commit message, a description or someone else's comment, is not enough, unless
it points to their own answer and you have read that. A re-review still gets the list of
fixed findings.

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
this limit by name, from a source that may go in a brief (above), and it is not about
security or data loss, cite that decision instead of raising the remark.

A raised nit that already has a finding ID keeps it; any other raised remark gets its
own stable ID, `review_pass:<review_pass_id>:<id>` in a structured record. The record
gives the raised severity and a confidence based on the evidence, and the point is no
longer listed with the unfixed remarks. A report-only review lists it with its findings.

In a structured record, the matching coverage entry is the one for the scope item that
contains or causes the problem, under the concern that the reviewer named with it, or
else the closest one listed for that item; for a problem in a file outside the scope
items, that is the changed item that causes it. The point belongs to
each pass that returned it and whose matching entry is `inspected_no_risk` or `finding`:
that entry is then `finding` and lists the ID. When none of them has such an entry, it
belongs to another pass of the batch that has one, because you confirmed it yourself. So
in a batch with complete coverage it is always an ordinary finding, and review-fix fixes
it. A blocked or incomplete entry never changes, so its gap stays visible. Only when no
pass of the batch has a complete matching entry, put the point in `remaining_items` and
nowhere else in the record; an audit or a sweep ends there, with the point as one of its
confirmed findings.

When another batch replaces the one that left such a remaining item, check the point
again yourself in it. Until then, keep it where the unfixed points are kept and leave it
out of what a reviewer reads. Count it there with the decisions not to fix a finding,
never with the remarks: you confirmed it, so losing it keeps the review not passed. If it
still holds, it is a finding of the new batch, recorded as above with an ID of that
batch, also when no reviewer returned it.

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
