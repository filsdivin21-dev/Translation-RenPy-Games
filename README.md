# Translation-RenPy-Games

Community-driven French translations library for Ren'Py games.

This repository hosts the tooling that makes the translations reproducible and
auditable.  It does **not** contain game assets or translated game content: the
games stay outside the repository and only the pipeline is versioned here.

## Status

Phase 1 delivers a standalone pipeline (extraction, masking, validation and
native `tl/` generation).  Phase 2 hardens it for **direct AI translation**:
masking is optional, and unmasked translations are still checked for tags,
interpolations, escapes and structure.  Phase 4 adds `native-build`, which
recomputes the identifiers Ren'Py itself generates, so a decompiled game can
receive real `translate <language> <identifier>:` blocks without an SDK, and
phase 5 validates the output with a real Ren'Py 8.5.1 engine (lint, catalogue
comparison, in-game run), phase 6 adds the generated menu filter
(`zz_menu_filter.rpy`) without which Ren'Py never translates menu choices, and
phase 7 adds Translation Skip (TS): configurable preserve/review/lock rules,
per-unit decisions, inventories and a final-validation gate.
It has no runtime dependency: Python 3.10+ and the standard library are enough.
See [`reports/PHASE1_REPORT.md`](reports/PHASE1_REPORT.md),
[`reports/PHASE2_REPORT.md`](reports/PHASE2_REPORT.md),
[`reports/PHASE4_REPORT.md`](reports/PHASE4_REPORT.md),
[`reports/PHASE5_REPORT.md`](reports/PHASE5_REPORT.md),
[`reports/PHASE6_REPORT.md`](reports/PHASE6_REPORT.md) and
[`reports/PHASE7_REPORT.md`](reports/PHASE7_REPORT.md) for exactly what is
tested, what is still missing and what was verified on real decompiled games.

## What the pipeline does

1. **Extract** translatable units from decompiled `.rpy` scripts (say
   statements, menu choices, `_()`/`_p()` strings, static screen text,
   triple-quoted monologues, `translate <lang> strings` keys).
2. **Mask** (optional) every protected fragment (`{b}`, `{color=#fff}`,
   `[player_name]`, `{{`, `[[`, `%%`, `\n`) behind opaque markers so it cannot
   be rewritten.  Direct, unmasked translations are supported and validated.
3. **Validate** each source/translation pair: every protected fragment must be
   present with the same multiplicity, no marker may survive, the result must be
   a valid Ren'Py literal, and no control character or prose-free value may
   slip through.
4. **Generate** native translation files (`native-build` writes real
   `<identifier>` blocks without an SDK, `generate` writes `strings` blocks):
   * `translate <language> strings:` with `old`/`new` pairs, or
   * `translate <language> <identifier>:` blocks filled into the skeletons
     produced by `renpy translate` (identifiers are never invented).
5. **Check** a generated or existing `tl/<language>` tree (language consistency,
   empty units, fake `auto_` identifiers, duplicates, token loss).

Two output layouts are supported:

| Layout | Output |
| --- | --- |
| `pc` | `game/tl/<language>/<path>.rpy` |
| `apk` | `assets/x-game/x-tl/x-<language>/x-<path>.rpy` |

## Quick start

```powershell
# 1. Inventory a decompiled game (read-only)
python -m renpy_pipeline scan path\to\decompiled\assets\x-game --json units.json

# 2. Optional: mask protected fragments before sending text to a translator.
#    Direct (unmasked) translation works too; skip this step for AI agents that
#    reliably preserve tags and interpolations.
python -m renpy_pipeline mask units.json --json masked.json

# 3. Validate a batch of translations: [{ "id", "source", "translation" }]
#    Provider-neutral aliases are accepted: unit_id/key for id, and
#    text/target/output for translation.
python -m renpy_pipeline validate pairs.json --json report.json

# 4. Generate tl/french files (refuses to overwrite by default)
python -m renpy_pipeline generate --units units.json --translations translations.json `
    --language french --layout pc --out path\to\project\game

# 5. Static checks on the result
python -m renpy_pipeline check path\to\project\game\tl\french --language french
```

The `--out` directory for `--layout pc` is the **`game/`** directory (the one
that contains `script.rpy`), not the project root.

### Working from an APK layout

```powershell
# Rebuild a clean game/ tree from assets/x-game (x- prefix stripped per component)
python -m renpy_pipeline prepare path\to\extracted\apk path\to\workdir

# Generate directly in APK layout (x- prefix added per component)
python -m renpy_pipeline generate ... --layout apk --out path\to\apk --force-language
```

### Native `renpy translate` skeletons

```powershell
# No SDK? Recompute the engine's identifiers from the sources themselves.
python -m renpy_pipeline native-build --units units.json `
    --translations translations.json --game path\to\project\game `
    --language french --layout pc --out path\to\project\game

python -m renpy_pipeline native-parse path\to\project\game\tl\french
python -m renpy_pipeline native-apply path\to\project\game\tl\french\script.rpy `
    --translations translations.json --out script.filled.rpy --language french
```

`native-apply` fills only empty literals; identifiers, comments and structure
are preserved byte for byte.  This is the preferred path when a Ren'Py SDK is
available, because the engine itself generated the identifiers.

## Safety rules

* The source game tree is only ever read.
* Generation refuses to overwrite existing files unless `--force` is passed.
* `config.language` is only written by an explicit `--force-language` flag.
* `audit-config` fails when a forced language has no matching `translate`
  blocks (the historical `French` / `French_AI` bug).

## Documentation

* [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — modules, data model, invariants.
* [`docs/AUDIT_FRENCH_LANGUAGE.md`](docs/AUDIT_FRENCH_LANGUAGE.md) — evidence and
  recommendation for the `French` / `French_AI` inconsistency.
* [`docs/HANDOFF.md`](docs/HANDOFF.md) — how to resume the work.
* [`reports/PHASE1_REPORT.md`](reports/PHASE1_REPORT.md) — phase 1 results.

## Tests

```powershell
python -m pytest
```

The engine-level lint test (`tests/test_sdk_lint.py`) is skipped unless
`RENPY_SDK` points to a working Ren'Py SDK.

## Installation

```powershell
# Clone the repository
git clone https://github.com/filsdivin21-dev/Translation-RenPy-Games.git
cd Translation-RenPy-Games

# Verify the pipeline (Python 3.10+ and pytest)
python -m pytest
python -m renpy_pipeline --help
```

No runtime dependency: Python 3.10+ and the standard library are enough.  The
Ren'Py SDK is only needed for the optional `tests/test_sdk_lint.py` (set
`RENPY_SDK` to a working SDK).

## Architecture

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).  One responsibility per
module in `renpy_pipeline/`: `scan`, `mask`, `strings`, `native`, `nativegen`,
`generate`, `validate`, `xprefix`, `skip`, `cli`.

## CLI commands

| Command | Purpose |
| --- | --- |
| `scan` | Inventory translatable units (say, menu, `_()`, `_p()`, screen text, monologues, `translate ... strings` keys) |
| `mask` | Mask protected fragments (`{b}`, `[player_name]`, `\\n`, ...) |
| `validate` | Validate source/translation pairs |
| `generate` | Write `translate <language> strings:` files (`pc` or `apk` layout) |
| `native-build` | Write `translate <language> <identifier>:` blocks (engine identifiers) |
| `native-parse` / `native-apply` | Fill `renpy translate` skeletons |
| `check` | Static checks on a `tl/<language>` tree |
| `audit-config` | Check `config.language` against existing translations |
| `skip-check` | Validate translations against a `translation_skip.json` |
| `skip-resolve` | Record a resolution for a Translation Skip rule |
| `prepare` | Rebuild a `game/` tree from an APK layout |

All commands support `--json` for machine-readable output.

## Configuration per game

Each game keeps its own `translation_skip.json` (see
`examples/translation_skip.json`):

```json
{
  "language": "french",
  "game": "07-UnspokenWords",
  "rules": [
    { "id": "ts-1", "source": "Hana", "action": "lock", "match": "word", "reason": "character name" },
    { "id": "ts-2", "source": "a tricky line", "action": "review", "match": "phrase", "reason": "ambiguous" }
  ],
  "resolutions": []
}
```

Rules are traceable and configurable; the translation model never decides on its
own what to protect.

## Translation Skip workflow

```powershell
# 1. Scan a game (read-only)
python -m renpy_pipeline scan path\to\game --json work\units.json

# 2. Translate (agent), then validate
python -m renpy_pipeline validate work\pairs.json

# 3. Check Translation Skip rules (blocks if an unresolved review remains)
python -m renpy_pipeline skip-check --config translation_skip.json --units work\units.json --translations work\translations.json --json work\skip_inventory.json --markdown work\skip_report.md

# 4. Resolve a flagged passage after human review
python -m renpy_pipeline skip-resolve --config translation_skip.json --rule ts-2 --unit "script.rpy:42" --note "approved"

# 5. Generate (held units are dropped automatically)
python -m renpy_pipeline generate --units work\units.json --translations work\translations.json --language french --out path\to\game\game --skip-config translation_skip.json --skip-inventory work\skip_inventory.json
python -m renpy_pipeline native-build --units work\units.json --translations work\translations.json --game path\to\game\game --language french --out path\to\game\game --skip-config translation_skip.json

# 6. Final checks
python -m renpy_pipeline check path\to\game\game\tl\french --language french --sources work\units.json
```

A `preserve` unit is not counted as a missing translation or an error.  An
unresolved `review` unit blocks final validation.  `TS-*` markers must never
appear in generated `.rpy` files (enforced by `check`).

## Complete translator-agent workflow

1. Clone the repository and run `python -m pytest`.
2. `scan` the decompiled game (read-only) into `work/units.json`.
3. (optional) `mask` protected fragments.
4. Translate the neutral JSON (`{unit_id: text}`) with any provider.
5. `validate` the pairs.
6. Apply `translation_skip.json` rules with `skip-check`.
7. `generate` / `native-build` with `--skip-config`.
8. `check` the resulting `tl/<language>` tree.
9. `audit-config` to verify `config.language`.
10. Commit the pipeline changes only; never commit game text, APKs, `out/`,
    `_inventory/` or `_reports/`.

## GitHub deposit

The pipeline lives on `main` of `filsdivin21-dev/Translation-RenPy-Games`.
Feature work happens on `feat/...` / `phase...` branches and is merged through
pull requests; nothing is merged automatically by the agent.

## Separation of responsibilities

- `renpy_pipeline/` — pipeline code (versioned).
- `tests/` — test suite (versioned).
- `examples/` — example configurations (versioned).
- `docs/`, `reports/` — documentation and phase reports (versioned).
- `out/`, `work/`, `*.apk`, game sources, generated translations — git-ignored
  and must stay outside the repository.

## Licence


Tooling only.  No game content is distributed from this repository; each
translation remains subject to the rights of its game.
