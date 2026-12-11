# npm package release

Sources retrieved 2026-12-11: npm Docs, *npm Unpublish Policy*
(https://docs.npmjs.com/policies/unpublish/). Recheck a deciding fact against
the source when it is older than the release.

## Find

- `package.json` name and version, `files` or `.npmignore`, the `publishConfig`
  and the CI publish job (and whether it publishes with provenance).
- The live versions and dist-tags: `npm view <name> versions dist-tags`.
- Who depends on the package, and which versions they pin.

## Stages

- A **dist-tag** is a label that `npm install <name>` resolves; `latest` is
  the default. Publish a pre-release (`2.3.0-rc.1`) under `next` or `beta`
  with `npm publish --tag next`, let users opt in, then move `latest`.
- Run `npm pack` and inspect the tarball before any publish: missing or extra
  files are the commonest bad release.

## Way back

- Point `latest` back to the last good version:
  `npm dist-tag add <name>@<good> latest`. New installs get the good version;
  lockfiles that already resolved the bad one keep it.
- Deprecate the bad version so installs warn:
  `npm deprecate <name>@<bad> "<reason, use <good>>"`.
- Publish a fixed higher version.
- Unpublishing is rarely available: within 72 hours only if no other public
  package depends on it; after 72 hours only if no dependents, fewer than 300
  downloads in the last week, and a single owner. Do not plan on it.

## Traps

- A version number, once published, can never be reused, even after
  unpublishing. Fix forward with a new number.
- A breaking change in a minor or patch version breaks every caret (`^`)
  range user on their next install.
- Unpublishing every version blocks new publishes of the name for 24 hours.
- Secrets or private files in the tarball: they are public at once; rotate
  the secret, do not rely on unpublishing.

## Watch

New issues and failing dependents' CI, download counts by version, and
reports in the first hours after `latest` moves.
