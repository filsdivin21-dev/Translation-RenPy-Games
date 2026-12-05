# Phase 10 report — First real translation pilot

## 1. Scanner corrections

Cause of the 4 warnings (02-Astreon, 03-ClownSquad, 06-Leviathan, 14-Mayfly):
files such as `x-custom_transitions/x-dreamy.rpy` contain `renpy.register_shader(...)`
calls with several triple-quoted arguments on the same physical line, e.g.
`""", fragment_functions="""`. The scanner treated the first `"""` on such a line
as an opening delimiter and closed it at the next `"""` on the same line, which
cascaded into an "unclosed triple-quoted string" at the next docstring.

Fix: `_extract_triple_strings` now tracks a column offset and can consume
multiple triple-quoted strings on the same line without skipping the remainder.
Result: 0 warnings on all 20 games; Leviathan recovered 29 previously-blanked
units (4483 -> 4512). Total Ren'Py units: 140 399.

Regression tests added in `tests/test_scan.py` (2 tests).

## 2. Pilot game and sample

- Reference (technical, not modified): `07-UnspokenWords` (20 French files left
  untouched).
- Pilot sample: `samples/pilot/game/script.rpy` (invented content, publishable),
  8 units (5 say, 2 menu, 1 python_string via `_p("""...""")`).

## 3. Translation Skip test results

- `skip-check` initially BLOCKED (1 unresolved `review`).
- After `skip-resolve`, gate PASS: review_pending=0, resolved=1, held=0,
  lock_violations=0.
- Inventory generated; `check_output_tree` returns [] (no TS markers).

## 4. Agent workflow test

- Translator side: scan -> translate -> validate -> skip-check -> generate ->
  native-build -> check. All succeed (0 errors; 1 expected warning on "...").
- PC side: `check` on `tl/french` reports 0 errors.
- Responsibilities kept separate: translator produces branches/artifacts, PC
  integrates; no overlap.

## 5. Storage solution

See `docs/STORAGE.md`. Recommended: private companion repository (Option A) as
source of truth, local staging (Option C) as operator working copy, object
storage (Option B) reserved for oversized assets. Public repo never receives
proprietary content.

## 6. Blockers

- Publication rights still unverified for all 21 games.
- Android build toolchain unavailable (carried over).
- `_p()` with regular (non-triple) strings is not scanned; use triple-quoted
  form or a plain say statement.

## Tests

`python -m pytest` -> 167 passed, 2 skipped.