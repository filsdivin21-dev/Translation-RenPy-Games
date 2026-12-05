# Android translation pack format and install options

## Context

On Android, a Ren'Py game ships as an APK containing the game data (scripts,
assets) in its assets. Ren'Py reads `game/tl/<language>/` from the same data
root it uses on PC. The challenge is that the app's data directory is not
directly writable by the user on stock Android, and the APK assets are read-only.

## Three install options (study)

### Option A — External loading of French files

- The player downloads the French pack (a zip of `french/`).
- The pack is placed in a location the game can read, e.g. a user-accessible
  directory exposed via Android storage (Documents/Download) or a path the
  game is configured to scan.
- The game (or a small loader) reads the external files at startup and overlays
  them on top of the bundled `tl/`.
- Pros: no APK modification, no root, reversible.
- Cons: requires the game to support external `tl/` loading or a compatible
  loader; not all Ren'Py Android builds expose this.

### Option B — Install into an accessible location used by the game

- Place the French files in the game's writable data directory (e.g.
  `/sdcard/Android/data/<package>/files/game/tl/french/` or the app's private
  data dir reachable via ADB/file manager).
- Ren'Py's Android runtime may read `tl/` from this location if configured.
- Pros: no APK modification, uses standard paths.
- Cons: path depends on the app/package and Android version; may require ADB
  or a file manager; scoped storage restrictions on Android 11+.

### Option C — Local application of the pack to the player's own copy (last resort)

- If neither A nor B works, the pack can be applied locally to the player's
  own copy of the game data using a helper tool that rewrites the APK's assets
  on the device (or repackages the APK locally).
- This produces a locally modified APK on the player's device only.
- We never distribute a modified APK. We distribute only the French files and
  (optionally) a documented procedure/tool for the player to apply them locally.
- Technical implications: requires build tooling (zipalign, signing with the
  player's own key or debug key), storage permissions, and re-installation of
  the app. May break updates and store verification.
- Permissions required: storage read/write, install from unknown sources
  (player-side), and the player accepts the risk.

## Standard Android pack contents

    game-id/android/french/
      *.rpy (and optional .rpyc)
      zz_menu_filter.rpy
      manifest.json   # same schema as PC, with android-specific fields
      INSTALL_ANDROID.md

Android-specific manifest additions:

```json
{
  "platform": "android",
  "package": "com.example.game",
  "min_android": "8.0",
  "install_option": "A|B|C",
  "external_path_hint": "/sdcard/... (if applicable)"
}
```

## Install / uninstall (player, generic)

- Option A/B: place files, launch game, select French.
- Option C: follow the documented local-application procedure (player's own
  device, player's own responsibility). Uninstall by restoring the original
  APK/data from backup.

## Hard rules

- No modified APK is ever distributed by us.
- No original APK or assets are redistributed.
- Any local modification is performed by the player on their own copy, at their
  own risk, and only when necessary.
- All operations remain subject to the developer's written authorization
  (permission H specifically covers player installation).
