# Android installation methods

See also `docs/compatibility/ANDROID_PACK_FORMAT.md`.

## Method A — External loading

Place the French pack in a location the game can read (Documents/Download or a
path the game scans). The game overlays it on the bundled `tl/`. No APK
modification. Reversible. Requires game support for external `tl/`.

## Method B — Install into accessible data dir

Place French files in the game's writable data directory
(`/sdcard/Android/data/<package>/files/game/tl/french/` or app private dir via
ADB/file manager). No APK modification. Path and scoped-storage limits apply.

## Method C — Local application (last resort)

Apply the pack locally to the player's own copy using a helper that rewrites
APK assets on-device. Produces a locally modified APK on the player's device
only. Never distributed by us. Requires build tooling, storage/install
permissions, and the player's acceptance of risk. May break updates.

## Status

Methods A and B are documented but unverified on a real device. Method C is
documented only. Verification pending on synthetic pilot APK build (environment
not ready: RAPT/JDK17).
