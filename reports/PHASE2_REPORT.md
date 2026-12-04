# Phase 2 — Audit, Hardening and Verification Report

- **Branch:** `feat/renpy-pipeline-phase2`
- **Base:** Phase 1 (`feat/renpy-pipeline-phase1`, `0c3d50c64e79025125581a181362245ad348392a`)
- **Date:** 2026-12-04
- **Scope:** audit and harden the existing Phase 1 pipeline for direct AI
  translation, add non-regression tests, run a real Ren'Py SDK lint, exercise a
  real decompiled game, and assess multi-agent compatibility.
- **Out of scope (respected):** Phase 3, merging PR #1, rewriting the pipeline,
  mass translation, importing game files, modifying APKs.

---

## 1. Executive summary

The Phase 1 architecture was kept.  Phase 2 fixes real defects found by
auditing the code against the Ren'Py 8.5.3 engine source, restores Phase 1 test
coverage that an uncommitted rewrite had removed, and adds coverage for direct
(unmasked) translations, triple-quoted monologues, screen text, multiline
`_p()` strings and provider-neutral translation files.

Key results:

| Check | Result |
| --- | --- |
| Test suite without SDK | **128 passed, 2 skipped** |
| Test suite with real Ren'Py SDK | **130 passed** |
| Real engine lint on clean fixture | **exit 0, clean** |
| Real engine lint on all-construct fixture | **exit 0, clean** |
| Real engine lint on realistic French direct translation | **exit 0, clean** |
| Real game `07-UnspokenWords` scan | **24 files, 906 units, 0 scan problems** |
| Real game all-unit validation (simulated) | **906 checked, 0 errors, 0 warnings** |
| Real game generated subset | **46 entries, check 0 errors** |
| Real game lint | **exit 0; 0 translation-file errors; 331 pre-existing missing-asset lines** |
| Multi-agent input formats | **neutral aliases and wrappers supported and tested** |

**Recommendation: GO for Phase 3 (conditional on human validation).**  The
pipeline is safe for direct AI translation, but Phase 3 should begin with a
full game install (assets present) and native identifier generation before any
mass translation.

---

## 2. Audit method

1. Read every pipeline module (`scan`, `strings`, `validate`, `mask`, `native`,
   `generate`, `cli`, `xprefix`) and the Phase 1 report/tests.
2. Compared string and monologue behavior with the real engine sources:
   `renpy/lexer.py` (`Lexer.string`, `Lexer.triple_string`),
   `renpy/parser.py` (monologue), `renpy/substitutions.py`,
   `renpy/translation/scanstrings.py`, `renpy/minstore.py` (`_p`).
3. Ran the Phase 1 suite to establish a baseline, then treated the uncommitted
   Phase 2 work as prior work to audit rather than overwrite blindly.
4. Installed and ran a real Ren'Py SDK (8.5.3.26051504) outside the repository.
5. Ran the complete workflow on a temp copy of `07-UnspokenWords`; the source
   game tree was never modified and no game file was added to the repository.

---

## 3. Issues found and fixed

| # | Severity | Issue | Fix |
| --- | --- | --- | --- |
| 1 | Low | Unused `import bisect` in `scan.py` | Removed |
| 2 | High | Units were sorted by `(line, id)`; ids are strings, so `#10` sorted before `#2`. A monologue with 10+ paragraphs was emitted out of order. | Stable sort by line only, preserving emission order for ties |
| 3 | High | The triple-string pre-pass did not track `translate`, `screen` or `python` blocks. A bare triple string inside `translate python` or a translation block could be extracted as a monologue. | Indent-tracked `translate_indent`, `screen_indent`, `python_indent`; translation blocks are never source units |
| 4 | Medium | Screen extraction produced false positives: pure interpolation (`"[config.name!t]"`), single symbols (`"<"`), and formatting residue (`"([persistent.font_size]px)"`). | Balanced-brace stripper plus a prose filter requiring real letters and rejecting `(px)`-style residue |
| 5 | High | Multiline `_p("""...""")` values (e.g. `define gui.about`) were not extracted. | Triple pre-pass extracts `_p`/`_`/`__`/`___` calls, parses them with `ast.literal_eval`, and mirrors `minstore._p` reformatting |
| 6 | Medium | Raw triple strings (`r"""..."""`) could be mistaken for a monologue. | Raw prefix detection requires a token boundary; raw monologues are returned as one untouched string |
| 7 | High | Validation lacked duplicate-id detection in `validate_pairs`. | `DUPLICATE_ID` error |
| 8 | Medium | Only NUL was rejected; other control characters could reach a `.rpy` file. | `CONTROL_CHAR` rejects U+0000–U+001F (except `\n\t\r`) and U+007F |
| 9 | Medium | A translation made only of tags/interpolations could pass silently. | `NO_PROSE` warning when the source has letters and the translation has none |
| 10 | Medium | Token reordering was only checked in strict mode, so the default path ignored it. | `TOKEN_ORDER` is a warning by default and an error in strict mode |
| 11 | High | Translation loading accepted only a dict or `[{id, translation}]`; provider-shaped or agent-shaped output failed. | `normalize_translations` accepts neutral aliases (`unit_id`/`key`, `text`/`target`/`output`), nested values, and `translations`/`results` wrappers |
| 12 | Medium | Generation keyed only by unit id; agents that key by source text produced nothing. | Generation accepts id-keyed or source-keyed maps; id wins on conflict |
| 13 | High | The uncommitted `test_validate.py` rewrite deleted Phase 1 regressions (language consistency, duplicate identifiers, strict order, unbalanced source, `check_tl_directory`, etc.). | Phase 1 tests restored alongside the new Phase 2 tests |
| 14 | Low | `ARCHITECTURE.md` and README still described screen/triple strings as unsupported and omitted new unit kinds. | Documentation updated |

Additional non-regression hardening: single-quoted and backtick literals are
recognized (`Lexer.string` accepts all three), and `strip_comment` now respects
all three quote styles.

---

## 4. What was tested

### 4.1 Test suite

Command (repository root):

```powershell
python -m pytest
$env:RENPY_SDK = "C:\...\renpy-8.5.3-sdk"
python -m pytest
```

| Run | Result |
| --- | --- |
| No SDK | **128 passed, 2 skipped** (`test_sdk_lint.py` skipped by design) |
| Real SDK | **130 passed, 0 failed** |

New/extended files:

- `tests/test_scan_extended.py` (15 tests) — monologues, delimiters, ordering,
  `{clear}`, docstrings, translate blocks, screen text/filtering/triple screen
  text, `_p` reformatting, unclosed triple strings.
- `tests/test_translation_formats.py` (6 tests) — neutral maps/lists/wrappers,
  validation aliases, source-keyed generation, CLI list with `text` key.
- `tests/test_validate.py` (31 tests) — restored Phase 1 regressions plus direct
  translation checks.
- `tests/test_strings.py` (19 tests) — added `reformat_p` and
  `parse_python_literal` coverage.
- `tests/test_sdk_lint.py` (2 tests) — clean fixture and all-construct fixture,
  both linted by the real engine.

### 4.2 Per-area test matrix

| Area | What is verified | Method | Result | Limitation |
| --- | --- | --- | --- | --- |
| Tags / variables | Missing, extra, reordered fragments | `validate_text` multiset + sequence | Errors for missing/extra; warning (error in strict) for reorder | Semantic tag validity is the engine's job |
| Escapes / special chars | `\{`, `\[`, `\%`, `\n`, `{{`, `[[`, `%%`, control chars | `strings.unescape` parity tests; control-char scan | Matches `Lexer.string`; control chars rejected | Does not prove the translation reads naturally |
| Literal validity | Round-trip parse/render | `strings.parse_literal` / `escape` | Invalid literals rejected | Not a full Ren'Py parser |
| Duplicate ids | Same id twice in a batch | `validate_pairs` | `DUPLICATE_ID` error | — |
| Prose-free output | Tags only, no letters | `mask.split_prose` heuristic | `NO_PROSE` warning | A warning, not a hard error |
| Direct translation | Unmasked pair with all fragments | `validate_text` | Passes without masking | Quality is not judged |
| Monologues | Paragraph splitting, delimiters, `{clear}`, raw, 12 parts | Synthetic scripts vs engine rules | Correct order and content | Real game had no monologue units |
| Screen text | Static literal, dynamic, `substitute False`, interpolation-only | `scan_text` | Only real prose extracted | Dynamic expressions intentionally skipped |
| Multiline `_p` | Reformatting and extraction | `reformat_p` + scan test | Matches `minstore._p` | Empty `_p("""\n""")` is skipped |
| Multi-agent formats | Neutral aliases/wrappers | `normalize_translations`, `validate_pairs`, `generate` | All accepted | Unknown fields are ignored |
| Engine syntax | Generated `.rpy` files | Real `renpy lint` | Clean fixtures exit 0 | Real decompiled game lacks assets |

---

## 5. Real Ren'Py SDK lint

- **SDK:** Ren'Py 8.5.3.26051504 at
  `C:\Users\Administrateur\AppData\Local\Temp\opencode\renpy-sdk\renpy-8.5.3-sdk`
  (outside the repository).
- **Command form:** `renpy.exe <project> lint`.

| Project | Content | Result |
| --- | --- | --- |
| `tests/fixtures/sample_game` | Phase 1 fixture | exit 0, clean |
| All-construct fixture | say, menu, `_()`, `_p()`, screen text, monologue, escapes | exit 0, clean |
| Realistic French project | 11 units, actual French, direct/unmasked | exit 0, clean |
| `07-UnspokenWords` copy | 24 scanned files + generated French subset | exit 0; 0 `tl/french` errors; 331 pre-existing asset lines |

The realistic French project is the strongest direct-translation proof: it was
scanned, validated with **0 errors**, generated into `tl/french`, checked with
**0 errors**, and linted by the real engine with a clean report.  It covers
say, menu, screen text, a two-paragraph monologue, `_p()` multiline text,
interpolations, tags and literal braces/brackets/percent.

### Real-game lint caveat

The decompiled corpus contains only `.rpy` files — no images or audio.  Lint
therefore reports **331 pre-existing missing-asset lines** (e.g.
`'bg 196' is not an image`, `'dooropen.mp3' is not loadable`) and one
pre-existing duplicate (`game/ui/styles.rpy:3 define gui.accent_color already
defined`).  These are environmental, not translation failures: there are
**zero** references to `tl/french` or `zz_language_force`, and no
`Traceback`/`SyntaxError`/`ParserError` in the 677-line report.  A clean
real-game lint requires a full game installation with its assets.

---

## 6. Real-game workflow — `07-UnspokenWords`

Work performed on
`C:\Users\Administrateur\AppData\Local\Temp\opencode\phase2-final`, a copy
outside the repository.  The source tree was read-only.

| Step | Command (abridged) | Result |
| --- | --- | --- |
| Prepare | `python -m renpy_pipeline prepare <x-game> <work>` | 65 files, 366,864 bytes copied |
| Scan | `python -m renpy_pipeline scan <work>\game --json units.json` | 24 files, **906 units**, 0 problems |
| Breakdown | — | say 654, python_string 234, menu 11, screen_string 7, monologue 0 |
| Validate all | `validate all-pairs.json` | **906 checked, 0 errors, 0 warnings** |
| Validate subset | `validate pairs.json` | **62 checked, 0 errors, 0 warnings** |
| Generate | `generate --language french --layout pc` | **46 entries**, 844 skipped (no translation) |
| Check | `check tl\french --language french --sources units.json` | **46 checked, 0 errors, 0 warnings** |
| Engine lint | `renpy.exe <work> lint` | exit 0; 0 translation-file errors |

The 62-unit subset contained all 7 screen strings, all 11 menu units, 12
`python_string` units and 32 say units.  Duplicate source strings collapsed to
46 generated `old`/`new` entries.  Translation was simulated with a
token-preserving `FR ` prefix; no mass or meaningful translation was produced.

Screen strings extracted from the real game (7 after filtering):

```
x-screens.rpy:155                         Shift+A
x-ui/.../x-extras.rpy:97                  PATRICAN
x-ui/.../x-extras.rpy:142                 vegasman2000
x-ui/.../x-extras.rpy:147                 Grizzlebubs, Masao, Taja, Sha, Aphasia
x-ui/.../x-gallery.rpy:160                LOCKED
x-ui/.../x-settings.rpy:39                English
x-ui/.../x-settings.rpy:41                Chinese
```

Pure-interpolation and formatting-only screen values were correctly excluded.

---

## 7. Multi-agent compatibility

The pipeline never depends on a provider response schema.  Agents normalize
their output to one of these neutral shapes:

```json
{"script.rpy:12": "Bonjour"}
```

```json
[{"id": "script.rpy:12", "translation": "Bonjour"}]
```

Accepted aliases (tested):

- id: `id`, `unit_id`, `key`
- translation: `translation`, `text`, `target`, `output`
- source: `source`, `original`
- wrapper: `{"translations": ...}` or `{"results": ...}`
- values may be nested objects such as `{"text": "..."}`

Generation also accepts source-keyed maps.  This makes OpenAI, Anthropic,
DeepSeek, Qwen and proprietary agent outputs interchangeable as long as the
agent emits one of these neutral forms.  No provider SDK, API key or network
call is part of the pipeline.

---

## 8. Remaining limitations

1. **The validator is not a Ren'Py parser.** It checks fragment preservation,
   literal validity, structure and duplicates; full syntax is proven only by
   the engine lint.  This is intentional and documented.
2. **Screen extraction is conservative.** Only static positional literals are
   extracted.  `text "..." + variable`, `substitute False`, and values without
   real prose are skipped to avoid changing executable structure.
3. **Monologue coverage is synthetic.** The implementation matches
   `Lexer.triple_string` and is tested with default/single/none delimiters,
   `{clear}`, raw strings and 12 paragraphs, but `07-UnspokenWords` contained no
   monologue units.
4. **`_p` empty values are skipped** (`if value:`), which is correct but means
   an intentionally empty `gui.about` produces no unit.
5. **Python strings not wrapped in `_()`/`_p()` are not extracted** by design;
   translating them would change program behavior.
6. **Real-game lint cannot be fully clean** with a decompiled corpus that lacks
   images/audio.  This is an environment limitation, not a pipeline defect.
7. **Length ratio and identical strings are warnings**, not errors, because
   short UI labels and proper nouns legitimately stay identical.
8. **Native mode still requires SDK-generated identifiers.** The strings mode
   needs no SDK but relies on exact `old` matching.

---

## 9. Compliance and safety

- No original APK was modified.
- No game file, asset or translation was added to the repository; all real-game
  work happened under `%TEMP%\opencode`.
- No mass translation was run; only a 62-unit representative subset was
  generated, plus token-preserving simulation for validation.
- PR #1 was not merged; work stays on `feat/renpy-pipeline-phase2`.
- The pipeline architecture was preserved; changes are targeted fixes and
  additive tests.
- No secret, API key or provider credential is used or stored.

---

## 10. GO / NO-GO for Phase 3

**GO — conditional.**

The Phase 2 objectives are met: direct translation works without masking,
unmasked output is validated, real engine lint works, screen/monologue/`_p`
coverage exists, the real game workflow succeeds, and multi-agent formats are
neutral.

Conditions before mass translation:

1. Human review and validation of this report.
2. Run Phase 3 against a **full game install with assets**, not a `.rpy`-only
   decompiled tree, so engine lint can be clean.
3. Prefer native identifier generation (`renpy translate`) for the production
   path; keep strings mode for SDK-free runs.
4. Keep the conservative screen filter; review any skipped dynamic screen text
   manually rather than loosening it.

---

## 11. Reproduction commands

```powershell
# Tests (no SDK)
python -m pytest

# Tests with the real SDK
$env:RENPY_SDK = "C:\Users\Administrateur\AppData\Local\Temp\opencode\renpy-sdk\renpy-8.5.3-sdk"
python -m pytest

# Real-game workflow (temp copy, outside the repository)
python -m renpy_pipeline prepare <x-game> <work>
python -m renpy_pipeline scan <work>\game --json <work>\units.json
python -m renpy_pipeline validate <work>\pairs.json --json <work>\validate.json
python -m renpy_pipeline generate --units <work>\units.json `
    --translations <work>\translations.json --language french `
    --layout pc --out <work>\game --force-language
python -m renpy_pipeline check <work>\game\tl\french --language french `
    --sources <work>\units.json

# Engine lint
renpy.exe <work> lint
```
