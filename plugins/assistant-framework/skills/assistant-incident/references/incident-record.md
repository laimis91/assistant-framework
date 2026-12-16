# Incident record and postmortem shapes

Use these shapes for the live record (step 8) and the postmortem (steps 11 to
13). Leave out a section only when it has nothing yet; write "unknown" for a
fact that is not established and "unassigned" for an owner not yet named,
rather than guessing.

## Live record

```markdown
# Incident: <what users cannot do> (<SEV>)

State: investigating | mitigating | mitigated | resolved
Started: <UTC time> (<person's local time>), established from <source>
Declared: <UTC time>
Next update due: <time>

## Impact
- Who and how many: <users, regions, platforms>; established from <source>
- Data: none affected | at risk | lost | corrupted | exposed

## Timeline (UTC)
- 14:02 Errors start (App Service log)
- 14:20 Incident declared, SEV2
- 14:26 Rolled back api to 1.4.1 (approved on card)
- 14:31 Error rate back to 0.2% over 5 minutes

## Changes made to production
| Time | Change | How to revert | Still in place |
|---|---|---|---|
| 14:26 | api rolled back 1.4.2 -> 1.4.1 | Redeploy 1.4.2 | yes |

## Kept from shipping again (step 7)
- Main deploys without a person choosing to: yes | no | unknown (treated as yes); source: <pipeline config or the person>
- Ways chosen, one line each with its owner: revert on main through assistant-workflow (<link>) | flag kept off | automatic deploys paused | not chosen yet; owner: <name or unassigned>

## Tried and result
- Restart of worker pool: no change in error rate

## Plan (remaining mitigations, ranked)
1. Turn off the `new_checkout` flag if errors return (fast, can be undone)
2. Fail over to the standby region (slower; undone by failing back)

## Open questions
- Which change in 1.4.2 caused the failures (for assistant-debugging)

## Updates sent
- 14:35 status page, approved text: "..."
```

Keep this file out of tracked files during the incident: the project's own
incident place only when it is private to the team and not tracked by Git,
otherwise a Git-ignored local file. Privacy is a fact with its source; in
doubt, use the local file. The person confirms the project's place on a card
before the first write there, and later updates need no card; until then, and
for a place in doubt, the record stays in the local file. Copying it to a place
readable outside the team (a company-wide wiki, a public tracker label) goes
on its own card. Reporter names, emails, raw logs and exploit
details stay out of anything readable outside the team or committed.

## Postmortem

```markdown
# Postmortem: <title>

Postmortem: <title>. Impact: <who, how long>. Actions: <n>, <m> tracked.

## Summary
Two or three sentences: what broke, for whom, how long, how it was stopped.

## Impact
Who, how many, how long, what data, and the severity, reviewed (state any
correction from the live rating).

## Detection
How it was found (alert, user report, a person noticed) and how long after it
started.

## Timeline
The live record's timeline, cleaned up, in UTC.

## Mitigation
What stopped the harm and how recovery was confirmed.

## Contributing causes
Several causes, each with its evidence or marked unconfirmed. Describe what
the system and process allowed, not who did what.

## What went well, what went badly, where we were lucky

## Actions
| Action | Type | Owner | Due | Tracking |
|---|---|---|---|---|
| Add an alert on checkout error rate above 1% | detect | <name> | <date> | #123 |
| Test the rollback steps for the api | mitigate | <name> | <date> | not tracked yet |
```

Type is one of prevent, detect or mitigate next time. A detection gap needs
at least one detect action. Remove reporter names, emails, secrets and raw
logs before this file is committed.
