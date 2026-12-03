# Handoff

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
* The local Ren'Py SDK (`renpy-8.5.3-sdk`) cannot run on this machine: the
  bundled interpreter has a frozen build prefix (`\home\tom\...`), so it fails
  with `ModuleNotFoundError: No module named 'encodings'`; `renpy.exe` fails the
  same way, and system Python cannot import the py312 C extensions.  As a
  consequence `tests/test_sdk_lint.py` is skipped unless `RENPY_SDK` points to
  a **working** SDK.
* The corpus lives in `C:\Users\Administrateur\Downloads\Translation-RenPy-Games`
  and is **not** a git repository.  It must stay outside this repository.
* Git credentials for `filsdivin21-dev` are in the Windows Credential Manager;
  the GitHub CLI (`gh`) is not installed.  `git ls-remote` works.

## What remains (phase 2 candidates)

1. Run `tests/test_sdk_lint.py` on a machine with a working Ren'Py SDK
   (`renpy lint` on a generated project) and record the result in the report.
2. Scan `screen`-language strings that are not wrapped in `_()`; today they are
   only covered by the native `renpy translate` route.
3. Support triple-quoted (monologue) strings.
4. Build a thin translation-provider interface (the pipeline deliberately stops
   at "masked text in / translations out").
5. Validate on the full 21-game corpus (outside the repository) and publish
   aggregate metrics only — never game text.
6. Rebuild/sign APKs is explicitly out of scope for phase 1.

## Conventions to preserve

* Canonical language id: lowercase `french` everywhere.
* JSON stores **logical** text; masking/validation use logical text; escaping
  happens only when writing `.rpy`.
* Never overwrite without an explicit `--force`.
* Never write `config.language` without `--force-language`.
* Never commit `out/`, `*.apk`, `_inventory/`, `_reports/` or any game text.
