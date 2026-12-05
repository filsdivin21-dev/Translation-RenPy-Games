# Synthetic Android pilot

This directory holds a synthetic Ren'Py project used to test the PC/Android
chain without touching proprietary games.

- `french-pack/`: a minimal French translation pack for the synthetic project.
- `renpy-project/`: a local copy of the Ren'Py SDK sample "the_question"
  (kept locally, gitignored due to binary assets). Recreate it by copying
  `<renpy-sdk>/the_question` to this path.

## Tests performed

- Ren'Py lint: passed.
- PC installer install/verify/uninstall: passed (backup + restore).
- Android build: NOT performed (RAPT/JDK17 not installed).

## Android build (manual, when environment is ready)

1. Install JDK 17, set ANDROID_HOME and JAVA_HOME.
2. Launch Ren'Py Launcher, select renpy-project, build Android (downloads RAPT).
3. Sign with a debug keystore (local only).
4. Install on device with adb, verify French, uninstall, verify baseline.
