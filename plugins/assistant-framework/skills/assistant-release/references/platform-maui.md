# Mobile app release (.NET MAUI and other App Store and Google Play apps)

Sources retrieved 2026-12-11: App Store Connect Help, *Release a version
update in phases*
(https://developer.apple.com/help/app-store-connect/update-your-app/release-a-version-update-in-phases);
Play Console Help, *Release app updates with staged rollouts*
(https://support.google.com/googleplay/android-developer/answer/6346149).
Recheck a deciding fact against the source when it is older than the release.

## Find

- Version and build numbers in the project file (`ApplicationDisplayVersion`,
  `ApplicationVersion` in a MAUI `.csproj`), the store listing's live version,
  and the CI signing and upload job.
- Local data the new version migrates: SQLite schema, preferences, files.
- The backend the app calls, and whether it must keep serving older app
  versions.

## Stages

- **Testing tracks first**: TestFlight for iOS, an internal or closed testing
  track on Google Play.
- **App Store phased release**: over 7 days, to 1, 2, 5, 10, 20, 50 and 100%
  of users with automatic updates on. It can be paused for up to 30 days in
  total. Anyone can still update by hand from the App Store at any time, so a
  pause limits only automatic updates.
- **Google Play staged rollout**: a percentage of users that you raise over
  time; for updates only, not a first release.

## Way back

- Google Play: halt the staged rollout. No more users get the version; users
  who already have it stay on it. Resume only if the build turns out fine;
  otherwise roll out a new release with a fixed build and a higher version
  code.
- App Store: pause the phased release, then submit a new version with a
  higher version number built from the last good code. Expect review time.
- There is no store-side downgrade for installed copies. Server-side flags or
  remote config are the only instant off switch for installed apps.

## Traps

- A local database migration the old version cannot read: back up the
  pre-migration data on the device before the new version writes it, and keep
  migrations additive.
- Removing a backend field or endpoint that older installed versions still
  use; users update weeks or months late.
- Reusing a build number: both stores reject it.

## Watch

Crash-free users and sessions per version (store consoles, or a crash
reporter such as Firebase Crashlytics or Sentry), store reviews mentioning the update, backend error
rate split by app version, and support mail. Phased releases run for days;
use the person's timed checklist and a scheduled check-in.
