# Sentinel checks

Sentinels are cheap, bounded checks that run during work Workflow already
does. They catch problems nobody asked about (a vulnerable package, an
irreversible data change, a code path nobody can see failing, finished work
that never ships) and recommend the skill that owns the fix. They report and
recommend; fixing is the target skill's job.

## Bounds

- Check only the projects and files the change touches.
- Use evidence the session already has, or a tool already installed. Install
  nothing and change no tracked file.
- Skip all sentinels on trivial work that skips verification selection, such
  as a one-word typo.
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
  fix what the change stands on before building on it.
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
| SN-DEP | 1 Inspect | A known vulnerable or end-of-life dependency or runtime in a touched project, from open security alerts the session can read, CI audit output, or an installed audit command (`dotnet list package --vulnerable`, `npm audit`) | Severity critical or high, in a package the change uses. An end-of-life runtime or package with no known critical or high vulnerability does not block; it is one additional-finding line | assistant-security's dependency audit |
| SN-DATA | 2 Plan | A schema migration, stored-format or save-file change, or a removed API field in the plan or diff | The removal and the code that stops using it are in the same pull request or deploy unit | assistant-release, to plan the rollback order: tolerate both shapes, change the data, then remove the old shape in a later release |
| SN-SIGNAL | 5 Review self-check | A new endpoint, background job or failure mode with no log, metric or error signal | Never; advisory | The readiness checklist line "Observability: new code paths have logging and/or metrics" |
| SN-SHIP | 6 Handoff | A user-facing change merged or ready to merge in a project with a discoverable deploy or publish path (CI deploy or publish job, package manifest with a publish step, store or installer config, OTA setup) | Never; one line naming the next step | assistant-release |

"User-facing" means the change alters behaviour, output, an API contract or a
shipped artifact that someone outside the repository sees. A change to tests,
internal tooling or documentation only is not user-facing.

## Examples

- SN-DEP blocking: the feature adds a JSON export using `Newtonsoft.Json`
  12.0.1, which the audit marks high severity. The plan's Decisions gains
  "Upgrade Newtonsoft.Json first (recommended) or build on the vulnerable
  version", and Build waits.
- SN-DEP outside the change: the audit marks `lodash` critical in the docs
  site, which this change does not touch. One line: "Additional finding:
  critical vulnerability in lodash in docs-site; recommend assistant-security's
  dependency audit."
- SN-DATA: the plan drops `Customers.LegacyPhone` in the same pull request as
  the code that stops reading it. The plan's Decisions gains "Split the drop
  into a later release (recommended), planned with assistant-release, or ship
  both together and lose the way back", and Build waits.
- SN-SIGNAL: a new nightly cleanup job catches exceptions and returns without
  logging. One line in the self-check recommends a log or metric.
- SN-SHIP: the handoff for a merged API change ends with "Next step: plan the
  release with assistant-release (deploy job found in
  `.github/workflows/deploy.yml`)."
