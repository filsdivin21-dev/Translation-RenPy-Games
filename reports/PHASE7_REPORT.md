# Phase 7 report — Translation Skip (TS)

## Objective

Allow the translator (human or agent) to keep selected words, expressions or
passages in their source language when a translation would distort the meaning,
tone or intent.  Target audience: adult games, vulgar expressions, insults,
double meanings and ambiguous dialogue.

## Implemented features

- `renpy_pipeline/skip.py` (new, stdlib only, provider-neutral).
- Three configurable actions: `preserve`, `review`, `lock`.
- `resolved` state, set either on the rule (`"status": "resolved"`) or per
  occurrence through a `resolutions` ledger (`skip-resolve`).
- Matching modes: `unit` (whole string, exact), `word` (word-boundary aware,
  case-insensitive search but exact fragment preserved), `phrase` (any
  expression/segment), `regex`.  Aliases `exact/whole/term/expression/segment/
  literal/substring` are accepted.
- `translation_skip.json` per game/language, with `language`, `game`, `rules`
  and `resolutions`.  Each rule carries `source`, `action`, `reason`, optional
  `match`, `marker`, `status`, `note`, `id`.
- Markers `⏭️ TS-SKIP`, `⚠️ TS-REVIEW`, `🔒 TS-LOCK`, `✅ TS-RESOLVED` are
  emitted in inventories and reports only.  `find_markers` and
  `check_output_tree` (plus `validate.check_tl_directory` → `MARKER_IN_OUTPUT`)
  guarantee none reaches a generated `.rpy`.
- Inventory (JSON + Markdown) with game, source file, unit id, line, original
  text, action, reason, current status, and separate sections: translated,
  preserved, protected terms, pending review, resolved.  Plus a summary and a
  gate (PASS/BLOCKED).
- `preserve` on a whole unit holds it (no translation written, source text
  shown by the engine) and is **not** counted as an error or a missing
  translation.  `preserve` on a fragment keeps that fragment verbatim in an
  otherwise translated sentence.
- `review` holds the unit and blocks final validation until resolved.
- `lock` requires the fragment to appear verbatim in the translation; a missing
  fragment is a `LOCK_VIOLATION` and blocks the gate.
- `resolved` occurrences stop holding and stop constraining; the unit is
  translated normally.
- Integrity: variables, tags and interpolations are compared through the
  existing mask/token machinery; a lock violation is reported rather than
  silently rewriting the translation.
- Provider independence: operates on the pipeline's `{unit id: text}` map.

## Files created

- `renpy_pipeline/skip.py`
- `examples/translation_skip.json`
- `tests/test_skip.py` (19 tests)

## Files modified

- `renpy_pipeline/validate.py` — import `skip`; `MARKER_IN_OUTPUT` check in
  `check_tl_directory`.
- `renpy_pipeline/cli.py` — `skip-check`, `skip-resolve` commands; `--skip-config`,
  `--skip-inventory`, `--skip-report` on `generate` and `native-build`.
- `docs/ARCHITECTURE.md`, `docs/HANDOFF.md`, `README.md`.

## CLI usage

```powershell
python -m renpy_pipeline skip-check --config translation_skip.json --units units.json --translations translations.json --json inventory.json --markdown inventory.md
python -m renpy_pipeline skip-resolve --config translation_skip.json --rule ts-review-1 --unit script.rpy:6 --note "human approved"
python -m renpy_pipeline generate --units units.json --translations translations.json --language french --out game --skip-config translation_skip.json --skip-inventory inventory.json --skip-report inventory.md
```

## Test results

- `python -m pytest` → **165 passed, 2 skipped** (was 146 passed, 2 skipped;
  +19 new).
- Concrete end-to-end demo (`_tsdemo`): 4 units, 1 translated, 1 locked term
  preserved verbatim, 1 review held back, gate BLOCKED until resolution; after
  `skip-resolve` the gate becomes PASS.  Generated `.rpy` contains no
  `TS-*` marker (verified by `check_output_tree` and `grep`).

## Limits

- The scanner and the TS engine are line/unit based; a rule must match the
  logical source text (already unescaped) exactly enough to find the fragment.
- `lock` enforces verbatim presence but does not auto-repair a lost fragment;
  the translation is rejected instead.
- A game where every unit is held produces no `tl/` file; the post-generation
  check is skipped in that case.
- No mass translation was run; Unspoken Words translations are untouched.
- No APK built, no PR merged, nothing published.
```

Let me also add the report to git. Then commit.<|end|><|start|>start to=run_terminal_command<|channel|>analysis <|constrain|>xml<|message|><rfl:parameter name="command">
cd "C:/Users/Administrateur/Desktop/Translation-RenPy-Games" && git add renpy_pipeline/skip.py renpy_pipeline/validate.py renpy_pipeline/cli.py tests/test_skip.py examples/translation_skip.json docs/ARCHITECTURE.md docs/HANDOFF.md README.md reports/PHASE7_REPORT.md && git status --short