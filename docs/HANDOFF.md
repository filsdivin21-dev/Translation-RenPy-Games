# Handoff

## State at the end of phase 7 (Translation Skip)

* Branch: `feat/renpy-pipeline-phase7-translation-skip` (from
  `feat/renpy-pipeline-phase6-menu-filter`).
* New module: `renpy_pipeline/skip.py` (provider-neutral).  New CLI commands:
  `skip-check`, `skip-resolve`.  `generate` and `native-build` accept
  `--skip-config`, `--skip-inventory`, `--skip-report`.
* Actions: `preserve` (whole unit held, or fragment kept verbatim), `review`
  (unit held, blocks the final gate until resolved), `lock` (fragment must
  appear verbatim), plus the `resolved` state via rule status or a resolution
  ledger.
* Markers (`TS-SKIP`, `TS-REVIEW`, `TS-LOCK`, `TS-RESOLVED`) live in reports
  and inventories only; `validate.check_tl_directory` raises `MARKER_IN_OUTPUT`
  if one reaches a generated `.rpy`.
* `preserve` units are not counted as missing translations or errors;
  unresolved `review` units block final validation.
* Example config: `examples/translation_skip.json`.
* Tests: `165 passed, 2 skipped` (19 new in `tests/test_skip.py`).
* No Unspoken Words translation modified; no APK built; no PR merged.

## State at the end of phase 6 (menu filter)

* Branch: `feat/renpy-pipeline-phase6-menu-filter` (from
  `feat/renpy-pipeline-phase5`).
* Menu captions and choices are now translated: the pipeline generates
  `tl/<language>/zz_menu_filter.rpy`, which installs
  `renpy.translate_string` as `config.say_menu_text_filter` at `init 999`,
  only when the game has not defined a filter itself, and keeps the source
  text when a catalogue entry is empty.
* Delivery `out/phase4_unspoken/game/tl/french/` now has 21 files; the 20
  pre-existing ones are **byte-identical** (SHA-256), so no translated text
  changed.
* Verified on the real Ren'Py 8.5.1 engine: French menus (`MENU 01..04`),
  French dialogue re-rendered, English unchanged, Chinese served by its own
  catalogue, Vietnamese kept on the source text by the fallback. Raw
  `translate_string` blanks the Vietnamese menus (its catalogue has 956
  blocks and 0 words), which is why the fallback is required.
* Lint: 0 exceptions and the same 2 pre-existing warnings as the no-French
  baseline; 481 blocks / 4 282 words in French.
* Tests: `146 passed, 2 skipped` (4 new `write_menu_filter` tests).
* Report: `reports/PHASE6_REPORT.md`. Captures:
  `out/phase5_validation/final_shots/menu_phone_real_french.png` (the game's
  own phone screen with the three French choices) and `menu_phone_french.png`.
* Validation harness fix: `build_validation_tree.py` now skips the shipped
  `tl/None/common.rpym(c)`, which duplicated the decompiled `common.rpy` and
  raised 766 start-up exceptions.
* Still open: Android build toolchain (RAPT/RENIOS, SDK/NDK/gradle, JDK 17)
  and the project signing key. No APK built, no PR merged, nothing published.

Reproduce the engine check (SDK path below, project in
`out/phase5_validation/french`):

```bash
cd C:/Users/Administrateur/Desktop/rnpy-sdk-8.5.1-isolated/renpy-8.5.1-sdk
./lib/py3-windows-x86_64/python.exe renpy.py <projet> lint
```

## State at the end of phase 5

* Branch: `feat/renpy-pipeline-phase5` (from `feat/renpy-pipeline-phase4`).
* A **working SDK** exists: Ren'Py **8.5.1** (the game's real version,
  `script_version.txt` = `(8, 5, 1)`) at
  `C:/Users/Administrateur/Desktop/rnpy-sdk-8.5.1-isolated/renpy-8.5.1-sdk`
  (official zip, SHA-256 `2a465844…4cfef7`, `unzip -t` clean). The broken 8.5.3
  copy under `Project Translator Py3` is untouched.
* The game runs: assets were re-extracted read-only from the APK and the project
  rebuilt in `out/phase5_validation/{baseline,french}/`. Dialogue and the quick
  menu are in French on screen; menu *choices* are not (see below).
* Two phase 4 defects found by the real lint and fixed in the pipeline:
  duplicate `strings` definitions across files (7 uncaught exceptions at start-up)
  and 11 orphan menu `translate` blocks. Menus are `strings`, not identifiers.
  Delivery is now 481 blocks + 229 string entries; **no French text changed**.
* Lint: French tree identical to the no-French baseline (0 errors,
  2 pre-existing warnings); 481/481 identifiers match the engine's catalogue.
* Tests: `142 passed, 2 skipped` (one regression test added).
* Report: `reports/PHASE5_REPORT.md`.
* Open: menu choices need `config.say_menu_text_filter =
  renpy.translate_string` to appear in French (verified working on a copy, not
  shipped because it changes runtime behaviour for every language).
* Android build is **not** ready: no RAPT/RENIOS, no Android SDK/NDK/gradle, no
  project keystore. See `reports/PHASE5_REPORT.md` §8.

Reproduce the engine check (SDK path above, project in `out/phase5_validation/french`):

```bash
cd C:/Users/Administrateur/Desktop/rnpy-sdk-8.5.1-isolated/renpy-8.5.1-sdk
./lib/py3-windows-x86_64/python.exe renpy.py <projet> lint
```

## State at the end of phase 4

* Branch: `feat/renpy-pipeline-phase4` (from `feat/renpy-pipeline-phase2`).
* New module: `renpy_pipeline/nativegen.py` (`native-build` CLI command) —
  recomputes the identifiers Ren'Py generates, so a decompiled game can get
  real `translate <language> <identifier>:` blocks without an SDK.
* Tests: `141 passed, 2 skipped`.
* Pilot `07-UnspokenWords`: 906 units scanned, 733 translatable units
  (667 distinct texts) translated, 492 `translate` blocks + 227 `strings`
  entries written, 0 validation error.  All 481 dialogue identifiers match the
  ones the engine generated for the same script.
* Report: `reports/PHASE4_REPORT.md`.
* No game text is committed: the generated `tl/french` tree lives in
  `out/phase4_unspoken/` (git-ignored).

To reproduce the pilot output (game kept outside the repository):

```powershell
python -m renpy_pipeline scan path\to\game --json out\units.json
# translate the JSON, then validate
python -m renpy_pipeline validate out\pairs.json --json out\validation.json
# dialogue + menu blocks (engine identifiers)
python -m renpy_pipeline native-build --units out\units.json `
    --translations out\translations.json --game path\to\game `
    --language french --layout pc --out path\to\game
# UI strings (`_()`, screen text) in the same tree
python -m renpy_pipeline generate --units out\ui_units.json `
    --translations out\translations.json --language french `
    --layout pc --out path\to\game --force
python -m renpy_pipeline check path\to\game\tl\french --language french --sources out\units.json
```

`native-build` and `generate` write the same relative file (e.g.
`script.rpy`), so run `native-build` last only if the strings file has already
been merged; otherwise concatenate both outputs per file, as the phase 4 build
script does.  Order inside a file does not matter to the engine.

## State at the end of phase 1

* Branch: `feat/renpy-pipeline-phase1` (from `main`, never modified directly).
* Package: `renpy_pipeline/` (standard library only, Python 3.10+).
* Tests: `tests/` — 86 passed, 1 skipped locally (see below).
* Docs: `docs/ARCHITECTURE.md`, `docs/AUDIT_FRENCH_LANGUAGE.md`, this file.
* Report: `reports/PHASE1_REPORT.md`.
* No game content, APK, inventory or report from the local corpus is committed.

## Run the pipeline

```powershell
cd path\to\Translation-RenPy-Games
python -m pytest
python -m renpy_pipeline --help
```

Typical iteration on one game:

```powershell
# game/ tree (already decompiled, outside this repo)
python -m renpy_pipeline scan path\to\game --json work\units.json
python -m renpy_pipeline mask work\units.json --json work\masked.json
# ... translate the masked text, produce work\translations.json ...
python -m renpy_pipeline validate work\pairs.json
python -m renpy_pipeline generate --units work\units.json `
    --translations work\translations.json --language french `
    --layout pc --out path\to\game --force-language
python -m renpy_pipeline check path\to\game\tl\french --language french --sources work\units.json
```

Use `work/` (git-ignored) or a directory outside the repository for all
intermediate files.

## Environment notes

* Local Python: 3.14.6 with pytest 9.1.1.  Python 3.11 is also installed; there
  is no 3.12.
* The local Ren'Py SDK (`renpy-8.5.3-sdk`) cannot run on this machine:
  the bundled interpreter has a frozen build prefix (`/home/tom/...`) **and**
  `lib/python3.12` has no standard library, so it fails with
  `ModuleNotFoundError: No module named 'encodings'`.  Supplying the official
  3.12 stdlib (`python-3.12.10-embed-amd64` → `lib/python312.zip`) makes the
  interpreter start, but the SDK sources are themselves incomplete:
  `bootstrap.py` has `try: pass` instead of importing Ren'Py, `import_all()`
  never imports `renpy.object`/`renpy.revertable`, and `renpy/display/core.py`
  then fails on `renpy.display.render`.  A real `lint` therefore needs a clean
  official SDK (or a Linux container), not a configuration fix.  The SDK was
  left untouched (temporary patches reverted, added zip removed) and
  `tests/test_sdk_lint.py` stays skipped unless `RENPY_SDK` points to a
  **working** SDK.
* The corpus lives in `C:\Users\Administrateur\Downloads\Translation-RenPy-Games`
  and is **not** a git repository.  It must stay outside this repository.
* Git credentials for `filsdivin21-dev` are in the Windows Credential Manager;
  the GitHub CLI (`gh`) is not installed.  `git ls-remote` works.

## What remains (phase 6 candidates)

1. Decide whether to ship `config.say_menu_text_filter = renpy.translate_string`
   so menu choices are French (tested on a copy; it affects every language).
2. Run `tests/test_sdk_lint.py` with `RENPY_SDK` pointing at the 8.5.1 tree and
   record it in the test suite instead of skipping.
3. Translate the engine `common` strings (532 in the generated catalogue across
   `tl/<lang>/common.rpy`) so built-in menus are French too.
4. Validate on the remaining 20 games (outside the repository) and publish
   aggregate metrics only — never game text.
5. Build a thin translation-provider interface (the pipeline deliberately stops
   at "texts in / translations out").
6. Android: install RAPT + RENIOS + cmdline-tools/NDK, then a **debug** APK.
   Signing with the production key stays out of scope (no key on this machine).

## Conventions to preserve

* Canonical language id: lowercase `french` everywhere.
* JSON stores **logical** text; masking/validation use logical text; escaping
  happens only when writing `.rpy`.
* Never overwrite without an explicit `--force`.
* Never write `config.language` without `--force-language`.
* Never commit `out/`, `*.apk`, `_inventory/`, `_reports/` or any game text.
