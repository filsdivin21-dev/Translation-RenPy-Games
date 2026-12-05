# Translation-RenPy-Games-Private (companion repo)

Private repository. Stores ONLY content whose storage/redistribution is
explicitly authorized. The public pipeline (`Translation-RenPy-Games`) and its
generic documentation stay in the public repository.

## Directory layout

- `games/` — one subfolder per authorized game (game id), containing only the
  authorized subset of `.rpy` source files.
- `sources/` — authorized source snapshots (extracted `.rpy` trees), referenced
  by game id and version.
- `configs/` — per-game pipeline configs (`translation_config.json` copies).
- `translations/fr/` — French translations produced by the translator agent,
  organized by game id.
- `skip_inventories/` — Translation Skip inventories and skip manifests.
- `validation_reports/` — check/validate reports per game and per batch.
- `manifests/` — SHA-256 manifests for every stored file.
- `docs/` — private notes, authorization correspondence, agent procedures.

## Rules

1. No APKs, no original archives, no proprietary assets beyond authorized
   `.rpy` text files.
2. No secrets, API keys, or GitHub tokens.
3. Every file must be listed in `manifests/` with its SHA-256.
4. A game is admitted only after its rights status is `AUTORISE` in the public
   repo's `games/rights_audit.json`.
5. Unresolved (`AUTORISATION NECESSAIRE` / `DROITS INCONNUS`) games are never
   imported.
6. `main` of this repo must never be merged automatically; changes arrive via
   dedicated branches per game/batch.

## Agent workflow

See `docs/AGENT_WORKFLOW.md` in the public repository for the agent split and
responsibilities.