# Game release (Steam and other stores)

Sources retrieved 2026-12-11: Steamworks Documentation, *Builds*
(https://partner.steamgames.com/doc/store/application/builds) and *Branches*
(https://partner.steamgames.com/doc/store/application/branches). Other stores
(itch.io, GOG, Epic, consoles) have their own rules; check the store's current
documentation before relying on one. Recheck a deciding fact against the
source when it is older than the release.

## Find

- The build pipeline (SteamPipe scripts, `steamcmd` upload, Unity or Godot
  export job), the build id live on each branch, and the depots.
- Save game format and location, and whether the new build migrates saves or
  cloud saves.
- Multiplayer or online services the game talks to, and whether old and new
  builds can play together.

## Stages

- A **beta branch**: a separate build that players opt into from the game's
  properties in the Steam client, optionally behind a password. Set the
  password before setting a build live on it to keep it private.
- Then the default branch.

## Way back

- On Steam, a previous build can be set live on the default branch again from
  the builds page in App Admin. For a released game, setting a build live on
  the default branch needs an extra confirmation through the Steam Mobile
  Authenticator or SMS, so the person who can approve it must be reachable.
- On stores without build selection, ship a higher version built from the last
  good code.

## Traps

- Save games migrated by the new build may not load in the previous one.
  Back up saves before migrating, keep the loader able to read the old
  format, and test loading a new-format save in the old build before relying
  on a rollback.
- Cloud saves sync the migrated file to every machine the player uses.
- Multiplayer: mixed old and new builds may not be able to play together;
  plan a version check.
- Unreleased games: setting a build live affects only partner accounts and key
  holders, so early stages are cheap there.

## Watch

Crash reports per build, Steam reviews and community discussion posts since
the update, refund or uninstall signals where available, and player reports
of lost or unreadable saves.
