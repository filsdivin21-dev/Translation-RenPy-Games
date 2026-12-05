# Pilot sample (Phase 10)

Invented Ren'Py game (no proprietary content) used to demonstrate the full
translation pipeline end to end before any mass translation.

Workflow exercised:
1. `scan` -> `work/pilot/units.json` (8 units)
2. Translation provided in `work/pilot/translations.json`
3. `skip-check` blocks on an unresolved `review` rule, then passes after
   `skip-resolve`
4. `generate` (strings layout) and `native-build` (native layout) both succeed
5. `check` reports 0 errors (1 warning: identical "...")
6. `skip.check_output_tree` returns [] (no TS markers)

Generated output: `samples/pilot/game/tl/french/script.rpy` (strings layout).
