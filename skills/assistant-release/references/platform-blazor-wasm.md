# Browser app release (Blazor WebAssembly and other single-page apps)

Sources retrieved 2026-12-11: Microsoft Learn, *ASP.NET Core Blazor
Progressive Web Application (PWA)*
(https://learn.microsoft.com/aspnet/core/blazor/progressive-web-app). Recheck
a deciding fact against the source when it is older than the release.

## Find

- Hosting: ASP.NET Core host, static host (Azure Static Web Apps, GitHub
  Pages, Cloudflare Pages, Netlify), or CDN. The hosting reference for that
  host applies to the deploy itself.
- Whether the app is a PWA with a service worker (`service-worker.js`,
  `service-worker.published.js`).
- The API the app calls, and who deploys it.

## Stages

- The host's preview or staging deployment for a check, then production.
- Feature flags read from configuration at start-up for gradual exposure.

## Way back

- Redeploy the previous build output, or use the host's rollback.
- A PWA does not switch at once: browsers fetch the new service worker in the
  background, and it activates only after every tab of the app is closed;
  refreshing is not enough. Users keep running the version from their last
  completed update, which can be any older version. A rollback reaches them
  the same slow way.

## Traps

- Deploying a backward-incompatible API change while old app versions are
  still open or cached. Keep the API additive, or block outdated app versions
  explicitly.
- Forcing `skipWaiting` to speed updates gives up the guarantee that all
  files come from one consistent cache.
- CDN or browser caching of `index.html` or the boot manifest mixing old and
  new files; register the service worker with `updateViaCache: 'none'`.

## Watch

Browser console errors and failed resource loads (integrity check failures),
API error rate split by app version where the app sends it, and support
reports of "stuck on old version".
