# Unspoken Words — Android audit

Game id: `07-UnspokenWords` (display: patrican UW). Status: AUTORISATION NECESSAIRE
(no written authorization obtained).

## Known facts (from manifest.json)

- Engine: Ren'Py
- Game version in source: 0.1-demoSC
- Build name: UnspokenWords
- APK file (reference): `com.patrican.uw-0-1780771514-release.apk`
- APK SHA-256 (recorded in manifest): `b3a887302b8a96fc2b4d04425244792dc0bd12908ff6ac39317ebdef729410cf`
- Extracted files: 75; decompiled .rpy: 65
- French already present: no
- Existing translation languages: chinese, vietnamese (+ None)
- Declared translate languages: chinese 27, vietnamese 30, None 1
- Units: not recorded in manifest (phase 4 reports ~733 translated units)
- Developer: Patrican (Patrican Games) — contact via Patreon
- Official site: https://www.patreon.com/Patrican
- Rights: no explicit license/TOS found (see rights_audit)

Note: the APK file is NOT present locally (only a partial `.mdm` download
metadata exists under Downloads). SHA-256 cannot be re-verified locally.

## What already works (from out/)

- Phase 4 pipeline completed for this game:
  - `out/phase4_unspoken/` contains decompiled scripts, work files, and a
    generated French `tl/french/` tree (20 .rpy files).
  - `out/phase4_unspoken/game/tl/french/` holds the French pack
    (options, screens, script, ui/screens/*).
  - `out/phase4_unspoken/final_verify.py` reports: scanned units 481?
    (translatable data), generated tree parsed, validation of all pairs,
    tl directory check, config.language audit.
- Phase 5 validation: `out/phase5_validation/` contains baseline/catalogue/
  chinese_filter trees and a catalogue comparison report.
- Menu filter (`zz_menu_filter.rpy`) generated (phase 6).
- Translation Skip (TS) inventory present: `games/07-UnspokenWords/translation_skip.json`.

## What remains to do

- Obtain written authorization from the developer (permission A-I, incl. F retention).
- Confirm the Ren'Py SDK version used to build the game (not recorded).
- Import authorized sources into the private companion repo.
- Re-run the full pipeline on the authorized source tree.
- Validate with a real Ren'Py 8.5.1 engine (lint + in-game run) — already
  partially done in phase 5.
- Build an Android APK of the synthetic pilot first (environment not ready).

## Missing Android tools

- RAPT not installed (launcher downloads it).
- JDK 17 recommended (only JDK 26 present).
- `ANDROID_HOME`/`JAVA_HOME` not set.
- No debug keystore yet.

## Obstacles to APK reconstruction

- No original APK present locally; only partial download metadata.
- RAPT download requires network and a compatible JDK.
- Rebuilding a proprietary APK requires the developer's authorization and
  signing key (we hold none). We will never redistribute a modified APK.
- Game content is proprietary; any rebuild is only for the player's own copy
  (Option C) and only with authorization.

## Conditions for testing on TECNO Camon 40 (Android 16)

- Device connected via USB with USB debugging enabled.
- `adb devices` shows the device.
- Install the synthetic pilot APK (debug, signed with our own debug key).
- Verify French displays in the synthetic pilot.
- Uninstall and confirm return to baseline.
- No proprietary game installed or tested without authorization.

## Android install feasibility (preliminary)

- Option A (external loading): unverified; depends on Ren'Py Android runtime
  reading external `tl/`. To be tested with the synthetic pilot.
- Option B (accessible data dir): path depends on package name and Android 16
  scoped storage; to be tested.
- Option C (local rebuild): requires RAPT + signing + storage/install
  permissions; last resort, player-side only.
