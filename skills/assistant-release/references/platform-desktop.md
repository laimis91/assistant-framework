# Desktop app and installer release

Sources retrieved 2026-12-11: electron-builder, *Auto Update*
(https://www.electron.build/v26/docs/features/auto-update); electron-updater
6.8.9 `AppUpdater` type definitions (`allowDowngrade`); Sparkle, *Publishing
an update* (https://sparkle-project.github.io/documentation/publishing/);
Microsoft Learn, *Gradual package rollout*
(https://learn.microsoft.com/windows/apps/publish/gradual-package-rollout).
Recheck a deciding fact against the source when it is older than the release.

## Find

- How users get the app: a download page, an update feed (electron-updater,
  Sparkle appcast, Squirrel or Velopack feed), the Microsoft Store, the Mac App
  Store, winget or Homebrew.
- The version in the project file and the feed's current entry.
- Local data the new version migrates: settings, a local database, saved
  files.

## Stages

- A beta or insider channel that users opt into.
- **electron-updater**: add `stagingPercentage: 10` to `latest.yml` to offer
  the update to 10% of users, then raise it.
- **Sparkle**: `sparkle:phasedRolloutInterval` spreads the update over 7
  groups; critical updates and manual checks ignore the phasing.
- **Microsoft Store**: gradual package rollout to a percentage of customers.

## Way back

- Stop the spread: remove or replace the bad entry in the update feed, pull
  the download, or in the Microsoft Store halt the package rollout. After a
  Store halt, new and updating customers get the previous submission's
  packages, but customers who already have the new packages keep them.
- Ship a higher version built from the last good code. With electron-updater
  a bad staged release is pulled by publishing a higher version; re-releasing
  the same version leaves affected users on the broken build.
- Updaters do not install a lower version number: electron-updater's
  `allowDowngrade` is off by default and applies only between channels.

## Traps

- Installed copies stay; there is no remote uninstall.
- A local data migration the previous version cannot read: back up the
  pre-migration data before the new version writes it, and tell affected users
  how to protect their files.
- An expired or changed code-signing certificate makes the updater or the OS
  reject the new build.
- A bug in the updater code itself strands users on the bad version; test the
  update from the new version to a later one before widening.

## Watch

Crash reports per version (Sentry, a crash reporter, Windows Error Reporting,
Microsoft Partner Center health data), update-feed download counts, store
reviews and support mail. Without any of these, say the release is unwatched.
