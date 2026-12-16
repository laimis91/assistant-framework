# Sentinel checks

Sentinels are cheap, bounded checks that run during work Workflow already
does. They catch problems nobody asked about (users hurt now, a vulnerable
package, an irreversible data change, a code path nobody can see failing,
finished work that never ships) and recommend the skill that owns the fix. They report and
recommend; fixing is the target skill's job.

## Bounds

- Check only the projects and files the change touches.
- Use evidence the session already has, or a tool already installed. Install
  nothing and change no tracked file.
- Skip all sentinels on trivial work that skips verification selection, such
  as a one-word typo, except SN-LIVE: a one-line fix for a failure hurting
  users now still gets its card.
- A check that sends data out or downloads runs only when the session already
  has that network authorization, as assistant-security's dependency audit
  requires: `npm audit` sends the dependency tree to the registry, and
  `dotnet list package --vulnerable` restores packages. Without that
  authorization, record the "not run" line below.

## Outcomes

- **Blocking finding in the area being changed**: the step back becomes an
  owed row in the plan's Decisions, recommended as an option ("fix the
  vulnerable package first through assistant-security, then build the
  feature"), and Build waits for the user's answer. A finding at Inspect is
  carried into the plan the same way. This is the refactor-first principle:
  fix what the change stands on before building on it. A blocking finding is
  an approval trigger: the plan becomes approval-required even for small
  work that would otherwise use an inline plan, and the step back is its
  first decision.
- **Immediate stop** (SN-LIVE only): users are hurt now, so the stop comes
  before any plan instead of becoming an owed Decisions row. One decision card
  offers "Mitigate first with assistant-incident (recommended), then fix" and
  "Continue; the harm is acceptable for now", and work waits for the answer.
- **Finding outside the change**: one line, labelled as an additional finding.
  Work continues.
- **Nothing found**: no output at all. Do not report that a sentinel passed.
- **Could not run** (no network authorization, tool missing): one line among
  the checks, such as "dependency sentinel not run: no audit tool installed".
  Never present it as a finding, and never leave it out, because silence would
  read as clean.

## The sentinels

| ID | Step | Fires on | Blocks when | Recommends |
|---|---|---|---|---|
| SN-LIVE | 1 Inspect | The request is about a failure in production or in users' hands that is hurting users now: a production URL, alert or log, user reports, "since the deploy", lost or corrupted user data, a shipped app or device failing for customers. Silent for a local or test-environment failure, one already mitigated, the fix-forward that assistant-incident or assistant-release's hotfix lane already chose and handed over, or a report that issue triage screened as not hurting users now and handed on | Always when it fires: before the plan (immediate stop) | assistant-incident, to mitigate first |
| SN-DEP | 1 Inspect | A known vulnerable or end-of-life dependency or runtime in a touched project, from open security alerts the session can read, CI audit output, or an installed audit command (`dotnet list package --vulnerable`, `npm audit`) | Severity critical or high, in a package the change uses. An end-of-life runtime or package with no known critical or high vulnerability does not block; it is one additional-finding line | assistant-security's dependency audit |
| SN-DATA | 2 Plan | A schema migration, stored-format or save-file change, or a removed API field, in the plan or diff, that the previous version cannot read. An additive change does not fire | The removal and the code that stops using it are in the same pull request or deploy unit | assistant-release, to plan the rollback order: tolerate both shapes, change the data, then remove the old shape in a later release |
| SN-SIGNAL | 5 Review self-check | A new endpoint, background job or failure mode with no log, metric or error signal, including offline products: an exception caught and dropped without a log, a crash path in a shipped app or game with no crash capture, an error shown to a user with no log they can export, or a new scheduled job with no heartbeat | Never; advisory | assistant-observability |
| SN-SHIP | 6 Handoff | A user-facing change merged or ready to merge in a project with a discoverable deploy or publish path (CI deploy or publish job, package manifest with a publish step, store or installer config, OTA setup) | Never; one line naming the next step | assistant-release |

"User-facing" means the change alters behaviour, output, an API contract or a
shipped artifact that someone outside the repository sees. A change to tests,
internal tooling or documentation only is not user-facing.

## Examples

- SN-LIVE: "Fix the checkout bug, customers have been getting errors since
  this morning's deploy." Before planning the fix, a card offers "Mitigate
  first with assistant-incident (recommended): roll back or turn off the flag,
  then fix" or "Continue with the fix; the harm is acceptable for now". A
  report that a test fails on a developer's machine gets no card, and neither
  does a fix that assistant-incident hands over saying it chose fix-forward
  because the fault predates every rollback target.
- SN-DEP blocking: the feature adds a JSON export using `Newtonsoft.Json`
  12.0.1, which the audit marks high severity. The plan's Decisions gains
  "Upgrade Newtonsoft.Json first (recommended) or build on the vulnerable
  version", and Build waits. On small work the same finding makes the plan
  approval-required: a one-line `--json` flag that serializes with the
  vulnerable package still waits for the answer.
- SN-DEP outside the change: the change adds an Export button to the reports
  web front end, whose `lodash` the audit marks critical, but the new code
  does not use lodash. One line: "Additional finding: critical vulnerability
  in lodash in reports-web, not used by this change; recommend
  assistant-security's dependency audit."
- SN-DATA: the plan drops `Customers.LegacyPhone` in the same pull request as
  the code that stops reading it. The plan's Decisions gains "Split the drop
  into a later release (recommended), planned with assistant-release, or ship
  both together and lose the way back", and Build waits.
- SN-SIGNAL: a new nightly cleanup job catches exceptions and returns without
  logging. One line in the self-check recommends a log and a heartbeat,
  planned with assistant-observability. In an offline desktop app, a new save
  path that swallows write errors gets the same one line: the user can export
  no log that would show the failure.
- SN-SHIP: the handoff for a merged API change ends with "Next step: plan the
  release with assistant-release (deploy job found in
  `.github/workflows/deploy.yml`)."
