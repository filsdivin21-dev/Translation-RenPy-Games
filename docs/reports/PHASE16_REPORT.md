# Phase 16 report — PC + Android chain finalization

## Scope

Audit of Unspoken Words, Android build environment preparation, synthetic
Ren'Py pilot project, PC installer, Android installation methods study,
compatibility diagnostic system. No proprietary content modified; no APK built
or tested on a device.

## Deliverables

- `docs/android/ANDROID_BUILD_ENVIRONMENT.md`
- `docs/android/UNSPOKEN_WORDS_ANDROID_AUDIT.md`
- `docs/installation/PC_INSTALLER.md`
- `docs/installation/ANDROID_INSTALLATION.md`
- `docs/compatibility/COMPATIBILITY_DIAGNOSTIC.md`
- `docs/reports/PHASE16_REPORT.md` (this file)
- `samples/android-pilot/renpy-project/` (synthetic Ren'Py project, copy of
  the_question sample)
- `samples/android-pilot/french-pack/` (synthetic French pack)
- `samples/pc-installation/installer.py`
- `renpy_pipeline/compatibility.py`
- `tests/test_compatibility.py`, `tests/test_pc_installer.py`
- `PROJECT-AUTONOMY-STATUS.md` updated

## Unspoken Words audit (summary)

- Engine: Ren'Py, version 0.1-demoSC, 65 decompiled scripts, 75 extracted files.
- French already present: no. Existing languages: chinese, vietnamese.
- Phase 4 French tree generated: 20 .rpy files under out/phase4_unspoken/game/tl/french/.
- Phase 5 validation performed (baseline/catalogue/chinese_filter + comparison).
- APK not present locally (only partial .mdm download metadata); SHA-256 recorded
  in manifest but cannot be re-verified locally.
- Authorization: none obtained (AUTORISATION NECESSAIRE).
- Ren'Py SDK version: not recorded.

## Android environment

- Java 26.0.1 present; Android SDK at C:\Users\Administrateur\Android\Sdk
  (platforms 35/36, build-tools 34/35, adb 37).
- Ren'Py SDK 8.5.1.25123106 present.
- RAPT: NOT installed. JDK 17 recommended (only JDK 26 present).
- ANDROID_HOME / JAVA_HOME: not set.
- Disk: ~16 GB free.

## Synthetic pilot (PC)

- Project: samples/android-pilot/renpy-project (Ren'Py sample, lint passed).
- French pack installed via installer.py: backup created, files copied, hashes
  verified. Uninstall restored the original. Ren'Py lint passed.

## Android install methods

- A (external loading), B (accessible data dir), C (local rebuild) documented.
- None verified on a real device. Method C is last resort, player-side only.
- No modified APK distributed.

## Compatibility diagnostic

- All 21 games classified. Godot (Phoenixes) -> NON_COMPATIBLE.
- Eden (downloader) -> COMPATIBLE_AVEC_ADAPTATION.
- All Ren'Py games -> COMPATIBLE_AVEC_ADAPTATION (SDK version unknown); would
  become COMPATIBLE once a verified SDK version is recorded.

## Tests

- 176 passed, 2 skipped (pytest, Python 3.14.6). New tests: 5 compatibility
  + 3 PC installer.

## Git

- Commit and push on phase8-final-integration.

## Remaining issues

- No authorization for any game.
- RAPT/JDK17 not installed; no Android APK built.
- No device testing performed (TECNO Camon 40 not connected/verified).
- Methods A/B unverified on real devices.
- Private companion repo not created.
