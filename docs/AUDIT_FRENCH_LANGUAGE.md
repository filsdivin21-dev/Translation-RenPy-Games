# Audit — the `French` / `French_AI` inconsistency

This document records the evidence collected before changing anything, as
required by phase 1.  Project Translator Py3 (PT3) was **read only**; no file of
that project was modified.  The new pipeline implements the correct behaviour
described at the end.

## Summary

PT3 does not use a single language name.  Depending on the entry point it writes
translations into `x-French` or `x-French_AI`, and one entry point even writes
`translate French` blocks inside the `x-French_AI` directory.  Because Ren'Py
keys translations by the *language name*, a mismatch makes the translation
invisible even when the files are present and syntactically valid.

Worse, `merger.py` writes `old`/`new` pairs under `translate French auto_N:`
(no `strings` keyword).  `old` and `new` are not Ren'Py statements, so the block
is a parse error; and `auto_N` is never an identifier produced by
`renpy translate`, so it could never match a source line anyway.

## Evidence (PT3, read-only)

| File | Line(s) | What it does | Verdict |
| --- | --- | --- | --- |
| `apk_patcher.py` | 26, 32, 38, 43, 48 | Creates `x-French_AI` and writes `x-language.rpy` with `define config.language = "French_AI"` | Self-consistent; has no caller inside the project, it is a standalone script |
| `core/renpy_generator.py` | 33, 84 | Writes into `x-French` and emits `translate French strings:` | Self-consistent, but **incompatible** with the `French_AI` forced by `apk_patcher.py` |
| `language_creator.py` | 25, 62 | `x-French_AI` + `translate French_AI strings:` | Consistent |
| `extractor.py` | 186, 205 | `x-French_AI` + `translate French_AI strings:` | Consistent |
| `merger.py` | 15, 25-26, 69-71 | Writes into `x-French_AI` but emits `translate French auto_{n}:` with `old`/`new` | **Double bug**: wrong language *and* invalid block |
| `validator.py` | 34, 46 | `if "translate French" in line` matches `translate French_AI`; `if " " in line` flags every line containing a space | **Broken validator** (false negatives + false positives) |

## Engine behaviour (Ren'Py 8.5.3 SDK)

The SDK was inspected to confirm what actually happens at runtime.

* `config.language` defaults to `None` in `renpy/common/00start.rpy:51`.
* `_init_language()` (`00start.rpy:76`) reads
  `os.environ.get("RENPY_LANGUAGE") or config.language or _preferences.language`
  (`00start.rpy:84`) and is called from the `_start` label
  (`00start.rpy:217`), i.e. **after** all `init` blocks.  A
  `define config.language = "..."` therefore does force the language.
* `renpy/config.py:1457` sets `defer_tl_scripts = False`: every `tl/` script is
  loaded at startup, not lazily.
* `renpy/translation/__init__.py:192` stores a translated unit as
  `self.language_translates[n.identifier, n.language] = n`.  The lookup key is
  the pair *(identifier, language)*: a `translate French ...` block is simply
  never consulted when the active language is `French_AI`.
* `renpy/parser.py:1313-1358`: `translate <lang> <id>:` requires a real block
  (`l.expect_block`); only the `strings`, `python` and `style` identifiers have
  special handling.  `old` / `new` are not statements, so
  `translate French auto_N:` + `old`/`new` is a syntax error.
* `renpy/parser.py:1315-1316` maps the literal language name `None` to the
  default language.  `translate None` blocks are default-language overrides and
  are **not** a selectable language (`known_languages()` explicitly excludes
  `None`, `renpy/translation/__init__.py:961-969`).

## Diagnosis

1. The language identifier must be identical in three places:
   the `tl/` directory name (after the APK `x-` prefix is stripped), the
   `translate <language>` keyword, and `config.language`.
2. PT3 violates this invariant in two independent ways (`French` vs
   `French_AI`), so the result depends on which entry point produced the files
   and which patch was applied last.
3. `auto_N` identifiers and `old`/`new` outside a `strings` block can never be
   applied by the engine.
4. The PT3 validator cannot detect any of this: it matches `translate French`
   inside `translate French_AI`, and treats any line with a space as an error.

## Recommendation (implemented by this pipeline)

* Use one canonical, lowercase identifier: **`french`**.
  * output directory `tl/french/` (APK: `assets/x-game/x-tl/x-french/`),
  * blocks `translate french ...`,
  * forced language `config.language = "french"` (only with an explicit flag).
* Never invent identifiers: consume the ones produced by
  `renpy translate <project> french` (`native.py`), or use `old`/`new` inside a
  real `translate french strings:` block (`generate.py`).
* Validate before writing and after writing:
  * `audit-config` rejects a forced language that has no matching `translate`
    blocks (this is exactly the PT3 failure),
  * `check` rejects `auto_` identifiers, empty units, wrong-language blocks,
    lost protected fragments and surviving mask markers.
* Treat `translate None` as the default-language override, never as a
  selectable language.

The regression tests in `tests/test_language_audit.py` encode these findings:
the historical PT3 layout is rejected, the corrected layout is accepted.
