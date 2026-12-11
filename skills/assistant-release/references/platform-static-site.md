# Static site release

Sources retrieved 2026-12-11: Cloudflare, *Rollbacks* for Pages
(https://developers.cloudflare.com/pages/configuration/rollbacks/). Netlify and
Vercel also keep deploy histories with a rollback; GitHub Pages has no
rollback of its own, so the way back there is to revert and redeploy. Check
the host's current documentation before relying on one. Recheck a deciding fact against the source when it is older than the
release.

## Find

- The host and its deploy trigger (push to a branch, CI job, manual upload).
- Preview deployments per pull request, if the host makes them.

## Stages

- A preview deployment checked by a person or a link checker, then
  production. Most static sites have no partial-traffic stage; the preview is
  the stage.

## Way back

- Use the host's rollback to a previous production deployment. On Cloudflare
  Pages, any successful production deployment that has not been deleted can
  be the target; deployments older than 30 days are deleted except the 100
  most recent and the current one, and preview deployments are not valid
  targets.
- Without a host rollback: revert the commit and let the deploy job run, or
  rebuild from the previous tag.

## Traps

- Changed or removed URLs: search engines, bookmarks and other sites break.
  Add redirects in the same release.
- CDN caches serving old files after a rollback until they expire or are
  purged.
- Generated sitemaps or feeds that other services fetch on a schedule.

## Watch

404 rate and broken links after the deploy, the main pages loading, and form
or search endpoints if the site has them.
