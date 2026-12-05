# Project autonomy status

## Global state

Phase 11 in progress: rights audit of 21 games completed (all AUTORISATION
NECESSAIRE); private companion repo template created locally; agent workflow
and creation procedure documented. No private repo created yet (no gh/token).

## Architecture

- Public repo: `Translation-RenPy-Games` — pipeline, generic docs, manifests,
  rights audit, samples, tests.
- Private repo (planned): `Translation-RenPy-Games-Private` — authorized game
  sources, translations, skip inventories, validation reports, SHA-256 manifests.

## Completed objectives

- Phase 7: Translation Skip module + tests.
- Phase 8: integration/GitHub, clone validation (165 passed, 2 skipped).
- Phase 9: 21 games prepared (manifests, scans, rights placeholder).
- Phase 10: scanner multi-triple fix, pilot end-to-end (167 passed, 2 skipped).
- Phase 11: rights audit (21 games), private repo template, agent workflow,
  creation procedure.

## In progress

- Creation of the actual private GitHub repository (manual, owner).
- Obtaining written authorizations from developers.

## Missing functionality

- Written authorization for every game (none obtained yet).
- Android build toolchain (carried over).
- Translation of any real game (blocked on authorization).

## Open problems

- No `gh` CLI / token: PRs and repo creation via web only.
- `_p()` non-triple strings not scanned.
- Publication rights unverified for all 21 games.

## Technical decisions

- All 21 games classified AUTORISATION NECESSAIRE; none AUTORISE/INTERDIT.
- Private companion repo as source of truth; public repo never receives
  proprietary content.
- Agent responsibilities strictly separated.

## Dependencies

- Authorization -> import into private repo -> pilot on real game.

## Tests

- 167 passed, 2 skipped (pytest, Python 3.14.6).

## Last commit

- 2f9c1ec (phase 11 rights audit + private repo template) on branch `phase8-final-integration`.

## Last backup

- None additional (Git history on origin).

## Next concrete action

- Permission request drafted for Artifice (Duve) in
  docs/permission_requests/01-Artifice.md (status: DRAFT, not sent).
- Reusable template: docs/permission_requests/TEMPLATE.md.
- No authorization received yet for any game.
- Send the request via Duve's preferred channel, then await written reply.
- Meanwhile, parallelizable work: prepare generic skip configs and pilot
  scaffolding for Artifice (no proprietary content).