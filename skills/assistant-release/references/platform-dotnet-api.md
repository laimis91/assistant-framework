# Web API and service release (ASP.NET Core, containers, App Service)

Sources retrieved 2026-12-11: Microsoft Learn, *Set up staging environments
in Azure App Service* (https://learn.microsoft.com/azure/app-service/deploy-staging-slots);
Microsoft Learn, *Applying migrations*
(https://learn.microsoft.com/ef/core/managing-schemas/migrations/applying);
Google SRE Workbook, *Canarying releases*
(https://sre.google/workbook/canarying-releases/). Recheck a deciding fact
against the source when it is older than the release.

## Find

- Deploy job in CI (`.github/workflows`, Azure Pipelines), `Dockerfile`,
  Kubernetes manifests or Helm chart, `fly.toml`, App Service or Bicep config.
- The live image tag or deployment id, read from the platform, not the repo.
- EF Core migrations added since the live version (`Migrations/` folder).

## Stages

- **Deployment slot** (App Service Standard, Premium or Isolated tiers):
  deploy to a staging slot, warm it up, then swap. "Swap with preview" applies
  production settings to the staging slot and pauses so you can test before
  completing.
- **Canary** on Kubernetes or a load balancer: a second deployment taking a
  small share of traffic; compare it with the old version on error rate and
  latency.
- **Feature flag** (for example `Microsoft.FeatureManagement`): ship dark,
  turn on for a group.

## Way back

- App Service: swap the same two slots again; that restores both to their
  pre-swap state. Settings marked as slot settings stay with their slot; app
  settings and connection strings not marked that way move with the swap, so
  check which side holds production secrets.
- Kubernetes: `kubectl rollout undo deployment/<name>` or redeploy the
  previous image tag. Keep previous tags; `latest` is not a way back.
- Container platforms in general: redeploy the previous image digest.
- Database: the code rollback leaves the schema as is. EF Core can generate a
  rollback script by passing a `from` migration newer than the `to` migration
  (`dotnet ef migrations script <From> <To>`), or a bundle can be run with the
  migration that should remain; both execute `Down` operations and may lose
  data. Test them before calling the way back tested.

## Traps

- A migration that drops or renames a column in the same deploy as the code
  that stops using it: the previous version crashes after rollback. Split it.
- Migrations applied at app start with several instances: before EF Core 9
  they can race. Prefer a migration bundle or a reviewed SQL script as its own
  deploy step; use an idempotent script when databases may be at different
  migrations.
- API contract removals while mobile, desktop or other-team clients still call
  them.
- Auto swap is not supported for Linux web apps or Web App for Containers.

## Watch

Request success rate, latency at the 95th or 99th percentile, error log rate
for the changed endpoints, and dependency failures, canary against control.
Health endpoint and restart counts during the first minutes after a swap.
