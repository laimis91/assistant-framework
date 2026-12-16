# Rollout checklist

Run this before showing a release plan, and again before each stage is
promoted. Mark each item done, not applicable with a reason, or open. An open
item in **Facts**, or a blocking data or compatibility finding, turns the
verdict line into `Release plan: blocked on <item>.`

## Facts

- [ ] What ships: version, artifact or build id, and the commit or tag it was
      built from (with how each was established); the version proposed from
      the project's scheme, with the rule used.
- [ ] Where it ships: environment, registry, store, channel or device group.
- [ ] What is live now, read from the target or stated by the person (say
      which), not assumed.
- [ ] Who is affected and what breaks for them if the release is bad.

## Way back

- [ ] Numbered rollback steps, each with its expected result.
- [ ] Way back marked tested, untested or none; untested or none carries the
      cheapest fix.
- [ ] Data changes (schema, stored format, save files, device config) checked
      against the previous version; any removal is split from the code that
      stops using it.
- [ ] Client compatibility: older clients still work, or a minimum supported
      version is enforced.
- [ ] Offline product: how to stop the spread, the next higher version, and a
      pre-migration backup of user data where data could be damaged.
- [ ] The previous artifact is still available (image tag, deployment, store
      build, firmware image, tagged Gerbers and BOM).

## Stages

- [ ] The smallest first stage the platform offers, with what it protects.
- [ ] What must be true to move to the next stage.
- [ ] Feature flags named, with their default state and who can turn them off.

## Watch

- [ ] Signals, no more than about a dozen, user-facing first.
- [ ] Threshold for "bad" per signal, and the window.
- [ ] Watcher named: pipeline, assistant during the session, or the person
      with timed checklist items.
- [ ] Gaps stated: signals that do not exist, or a window nobody watches.

## Approval and close-out

- [ ] One decision card per external action, or one card for the whole lane
      under "asap", naming what ships and where. A promotion after a stage
      with no signal gets its own card saying the stage was not watched.
- [ ] Deferred checks listed (hotfix lane).
- [ ] Release notes routed to assistant-docs.
- [ ] Record of what shipped, stages run, what the watch saw, and any
      rollback, in the project's usual place.
- [ ] After a rollback approved on the release card with no incident open
      (assistant-incident keeps it out otherwise): whether merges deploy
      automatically, and how the bad
      change is kept from shipping again (revert on the main branch, flag
      kept off, or automatic deploys paused), recommended on a card.
- [ ] Reported issues this release fixes, noted at entry, or "reported-issues
      check not run: <reason>"; nothing when none are fixed; handed to
      assistant-issue-triage once the final stage ran, unless the release was
      rolled back.
- [ ] Hotfix merged back to the main branch and a short postmortem
      recommended; when users were hurt, the response and postmortem handed
      to assistant-incident.

## Rollout items moved from merge-time readiness

These Large-change items from Workflow's release readiness checklist are
planned here:

- Rollback plan defined: feature flag available, data migration reversible,
  revert commit sufficient, rollback tested or steps documented.
- Deploy strategy defined: direct, canary, blue-green (two full environments,
  traffic switched between them), slot swap, phased store release.
- SLO impact assessed: which stated reliability targets the release could
  move, and the threshold that triggers rollback.
- Runbook updated for on-call: the rollback steps above, where the person who
  answers alerts can find them.
