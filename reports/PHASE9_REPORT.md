# Phase 9 report — Preparation of the 21 extracted games

## Objective

Prepare the 21 already-inventoried games so a translator agent can handle each one
individually from GitHub, without mass translation and without publishing
proprietary content.

## Inventory verification

- Source directory `C:/Users/Administrateur/Downloads/Ren'Py Games` : 21 APK files.
- Staging directory `C:/Users/Administrateur/Downloads/Translation-RenPy-Games` : 21 game folders (01..21) + `_inventory/` + `_reports/`.
- APK SHA-256 re-checked against `_inventory/apk_sha256.json` : **21/21 identical** (no original APK modified).
- Engine counts : 20 Ren'Py + 1 Godot (17-Phoenixes).
- Files extracted total : 7 130 (matches the initial inventory).
- Decompiled `.rpy` total : 1 304 (matches the initial inventory).

## Preparation performed

For each of the 21 games:
- `games/<id>/manifest.json` : metadata, engine, version, source language, counts,
  scan result (counts by kind, problems), rights status, local source path.
- `games/<id>/translation_skip.json` : empty Translation Skip template.
- `games/<id>/README.md` : per-game notes, usage, adaptations.
- `games/games_index.json` : synthetic index of all 21 games.
- `games/README.md`, `games/PUBLICATION_RIGHTS.md`.

## Scan results (Ren'Py games, read-only)

Pipeline command: `python -m renpy_pipeline scan <game>/decompiled`.

| Game | Units | menu | say | python_string | screen_string | monologue | Problems |
|---|---:|---:|---:|---:|---:|---:|---:|
| 01-Artifice | 9 817 | 23 | 9 285 | 504 | 5 | 0 | 0 |
| 02-Astreon | 22 102 | 96 | 20 007 | 1 963 | 36 | 0 | 5 |
| 03-ClownSquad | 5 964 | 0 | 5 765 | 173 | 26 | 0 | 5 |
| 04-F60Collection | 5 524 | 110 | 3 670 | 1 738 | 6 | 0 | 0 |
| 05-LensLust | 3 454 | 36 | 3 269 | 138 | 11 | 0 | 0 |
| 06-Leviathan | 4 483 | 87 | 4 191 | 187 | 18 | 0 | 5 |
| 07-UnspokenWords | 906 | 11 | 654 | 234 | 7 | 0 | 0 |
| 08-BoundByBlood | 1 317 | 2 | 1 091 | 120 | 103 | 1 | 0 |
| 09-CorrectionalChurch | 3 656 | 57 | 3 382 | 215 | 2 | 0 | 0 |
| 10-Crossrealm | 12 233 | 208 | 11 755 | 207 | 63 | 0 | 0 |
| 11-Dawnfall | 2 147 | 71 | 1 940 | 134 | 2 | 0 | 0 |
| 12-EdenCh6Part1 | 208 | 0 | 99 | 108 | 1 | 0 | 0 |
| 13-FindingMia | 6 153 | 33 | 5 957 | 120 | 43 | 0 | 0 |
| 14-Mayfly | 6 739 | 44 | 6 487 | 207 | 1 | 0 | 5 |
| 15-NewHorizon | 20 191 | 230 | 19 624 | 298 | 39 | 0 | 0 |
| 16-ORIGIN | 1 930 | 44 | 1 655 | 177 | 54 | 0 | 0 |
| 18-Sicae | 14 322 | 140 | 14 065 | 107 | 10 | 0 | 0 |
| 19-TheDarknessWithin | 2 736 | 26 | 2 379 | 323 | 2 | 6 | 0 |
| 20-UnderYourSpell | 12 481 | 632 | 11 150 | 635 | 22 | 42 | 0 |
| 21-VANIAR | 4 007 | 16 | 3 859 | 124 | 8 | 0 | 0 |

Total Ren'Py units : **140 370**. 17-Phoenixes (Godot) excluded from scanning.

## Compatibility with the Phase 8 pipeline

- All 20 Ren'Py games scan successfully and produce units consumable by `mask`,
  `validate`, `generate`, `native-build` and `skip-check`.
- 4 games (02, 03, 06, 14) emit 5 "unclosed triple-quoted string" warnings each,
  coming from shared custom-transition templates. Adaptation required: handle these
  files manually or extend the scanner's triple-quote handling. They do not block
  the scan (units are still produced).
- 17-Phoenixes is Godot: the Ren'Py pipeline must not be applied; listed
  separately with `renpy_pipeline_applicable: false`.
- 01-Artifice already ships 11 French files: do not overwrite; use as reference.

## Publication rights

No publication authorization is established for any game's proprietary content.
All 21 games are classified **"authorization to obtain / rights unknown"** and
their source files stay local (`PUBLICATION_RIGHTS.md`). Only manifests,
configurations and reports are versioned.

## GitHub organization

```
games/
  README.md, games_index.json, PUBLICATION_RIGHTS.md
  <id>/  manifest.json, translation_skip.json, README.md
```

Pipeline, configurations, manifests, authorized sources, translations and
validation reports are kept separate; one directory per game; no mixing.

## Games ready for translation

All 20 Ren'Py games are scannable and ready for an agent to start on
individually. 17-Phoenixes requires a separate Godot workflow (out of scope).

## Blockers

- Publication rights unverified for every game.
- 4 games with triple-quote scanner warnings (adaptation needed).
- Android build toolchain still unavailable (carried over from Phase 8).

## Commits / branch

- Branch : `phase8-final-integration` (extended with Phase 9 work).
- New directory : `games/` (21 subdirectories + index + rights doc).
- New report : `reports/PHASE9_REPORT.md`.
- No APK, no `out/`, no source text committed.

## Tests

`python -m pytest` → 165 passed, 2 skipped (unchanged).
