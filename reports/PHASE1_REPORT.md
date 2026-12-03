# Phase 1 report — standalone Ren'Py translation pipeline

Date: 2026-12-03
Branch: `feat/renpy-pipeline-phase1`
Base: `main` @ `a9a04a2` (never modified)

## 1. Objective

Build, test and document a reusable Ren'Py translation pipeline that does not
depend on Project Translator Py3, without translating content in bulk, without
modifying any APK, and without importing game assets into the repository.
Deliver it on a dedicated branch with a pull request.

## 2. Delivered

| Item | Path |
| --- | --- |
| Package (8 modules) | `renpy_pipeline/` |
| CLI entry point | `python -m renpy_pipeline` |
| Tests (86 passed, 1 skipped) | `tests/` |
| Architecture | `docs/ARCHITECTURE.md` |
| `French` / `French_AI` audit | `docs/AUDIT_FRENCH_LANGUAGE.md` |
| Handoff | `docs/HANDOFF.md` |
| Packaging / test config | `pyproject.toml`, `.gitignore` |
| Updated README | `README.md` |

The package uses only the Python standard library.  It imports nothing from
Project Translator Py3; that project was read for the audit only.

## 3. What works (verified)

### 3.1 Test suite

```
python -m pytest
86 passed, 1 skipped in 1.10s
```

Covered:

* literal escaping/unescaping against the engine rules (`\{`, `\[`, `\%`,
  `\n`, `\uXXXX`, whitespace collapsing, raw strings);
* masking/restoration of tags, interpolations, escapes and newlines, including
  reordering and unknown-marker rejection;
* scanning of say statements, menu choices, `_()` calls, `translate ... strings`
  blocks, comment/escape handling, blacklist of non-dialogue statements,
  exclusion of `tl/` directories;
* validation of missing/extra/reordered tokens, empty translations, surviving
  markers, unbalanced tags, language consistency;
* generation in `pc` and `apk` layouts, duplicate collapsing, conflict
  detection, overwrite refusal, force-language file;
* native skeleton parsing and filling, multi-statement blocks, language
  mismatch, unknown keys;
* `x-` prefix add/strip, project preparation from `assets/x-game`, refusal to
  overwrite;
* CLI end-to-end (`scan` → `generate` → `check`) and exit codes;
* regression tests encoding the PT3 audit findings.

The skipped test is `tests/test_sdk_lint.py`: it needs a working Ren'Py SDK and
is skipped when `RENPY_SDK` is unset.  See §6.

### 3.2 Real-world smoke test (outside the repository)

One real decompiled game (13 `.rpy` files) was scanned read-only:

```
files scanned: 13
units found:   9746
  menu: 23
  python_string: 438
  say: 9285
problems: 0
```

Identity translations (each source mapped to itself, used only to exercise the
pipeline — **not** a translation) were generated:

```
generated files: 10
entries:         9264   (482 duplicate source strings collapsed)
check:           ok, 9264 units checked, 0 errors, 9264 identical warnings
```

The generated tree was written to a temporary directory and never committed.

### 3.3 Existing translation corpus (read-only audit)

The native parser read an existing `tl/french` tree produced for that game:

```
units: 9753
pending (empty translation): 300
```

The validator then reported, on this real data:

* 300 `EMPTY_TRANSLATION` (real gaps in the existing translation);
* 5 `TOKEN_MISSING` — protected fragments dropped by the existing translation
  (e.g. an interpolation and italics/newline markers);
* 2 `DUPLICATE_IDENTIFIER` — the same identifier appears twice with different
  text, so the engine silently keeps only the last block.

No game text is reproduced here; only aggregate counts and defect categories.
This demonstrates that the gate catches real defects, not just synthetic ones.

### 3.4 Language audit

`audit-config` was run on the same game:

```
WARN LANGUAGE_NOT_FORCED: no config.language assignment found;
     available: ['chinese', 'french', 'indonesia', 'spanish']
```

The game uses its own in-game language selector, which is a legitimate setup.
`translate None` blocks (default-language overrides) are correctly excluded from
the list of selectable languages.

## 4. `French` / `French_AI` audit — conclusion

Full evidence is in `docs/AUDIT_FRENCH_LANGUAGE.md`.  In short:

* PT3 is internally inconsistent: `renpy_generator.py` writes
  `x-French` + `translate French strings:`, while `apk_patcher.py`,
  `language_creator.py` and `extractor.py` use `French_AI`; `merger.py` writes
  into `x-French_AI` but emits `translate French auto_N:` blocks.
* Ren'Py keys translations by *(identifier, language)*
  (`renpy/translation/__init__.py:192`), so a forced `French_AI` never sees
  `translate French` blocks.
* `old`/`new` outside a `strings` block is a syntax error
  (`renpy/parser.py:1313-1358`), and `auto_N` is never an engine identifier.
* The PT3 `validator.py` cannot detect any of this.

The new pipeline uses the single canonical id **`french`**, consumes
engine-generated identifiers, and rejects `auto_` identifiers, wrong-language
blocks and `config.language` values without matching `translate` blocks.

## 5. Constraints respected

* `main` was not modified; all work is on `feat/renpy-pipeline-phase1`.
* No game, APK or extracted asset was added to the repository.
* No bulk translation was run; the only generated text was identity text in a
  temporary directory for the smoke test.
* No original APK was modified; the pipeline only reads source trees.
* No secret or API key is present in the code or docs.
* The local `_inventory/` and `_reports/` folders (which reference proprietary
  games) are not committed.

## 6. What is not done / not verified

| Item | Status |
| --- | --- |
| `renpy lint` on generated files | **Not executed locally.** The bundled SDK interpreter is broken on this machine (frozen build prefix → `ModuleNotFoundError: encodings`); system Python 3.14 cannot load the py312 C extensions. The test is present and auto-skips without `RENPY_SDK`. |
| `renpy translate` skeleton generation | Not executed locally (same SDK issue). The parser/filler is tested on a fixture that reproduces the skeleton format. |
| Screen-language strings without `_()` | Not extracted by the scanner; covered only by the native route. |
| Triple-quoted / monologue strings | Not scanned yet. |
| Translation quality | Out of scope: the pipeline validates structure, not meaning. |
| APK rebuild/sign | Out of scope for phase 1. |
| Full 21-game corpus | Only one game was used for the smoke test; no aggregate corpus report yet. |

No item above is claimed as done.

## 7. Reproduce the checks

```powershell
python -m pytest
python -m renpy_pipeline scan <game> --json work\units.json
python -m renpy_pipeline generate --units work\units.json `
    --translations work\identity.json --language french `
    --layout pc --out work\project\game
python -m renpy_pipeline check work\project\game\tl\french --language french
python -m renpy_pipeline audit-config <game>
```

## 8. Next step

Open the pull request from `feat/renpy-pipeline-phase1` to `main`.  Phase 2
should start with running the engine lint test on a working SDK, then extend
coverage to screen strings and monologue blocks.
