# Project autonomy status

## Global state

Phase 15 complete: PC/Android dual-compatibility preparation done (matrix,
pack formats, deliverable structure). Phase 14 requests remain DRAFT. No APK
distribution is requested. All drafts remain DRAFT; no written authorization
received for any game; all legal statuses remain AUTORISATION NECESSAIRE.
Private companion repo not yet created (no gh/token); template exists locally.
No proprietary content imported.

## Architecture

- Public repo: `Translation-RenPy-Games` — pipeline, generic docs, manifests,
  rights audit, samples, tests.
- Private repo (planned): `Translation-RenPy-Games-Private` — authorized game
  sources, translations, skip inventories, validation reports, SHA-256 manifests.
- Deliverable: French translation files only (no APKs, no original assets).

## Completed objectives

- Phase 7: Translation Skip module + tests.
- Phase 8: integration/GitHub, clone validation (165 passed, 2 skipped).
- Phase 9: 21 games prepared (manifests, scans, rights placeholder).
- Phase 10: scanner multi-triple fix, pilot end-to-end (167 passed, 2 skipped).
- Phase 11: rights audit (21 games), private repo template, agent workflow,
  creation procedure.
- Phase 12: 21 personalized DRAFT authorization requests (old A-I incl. APK).
- Phase 14: 21 requests adapted to community model (new A-I, no APK), TEMPLATE.md,
  CONTACT_TRACKER.md (new permission columns), COMMUNITY_TRANSLATION_POLICY.md,
  PHASE14_REPORT.md.
- Phase 15: PC/Android compatibility matrix, PC/Android pack formats, deliverable
  structure, translations/README.md, CONTACT_TRACKER.md permission F column.
- Phase 16: Unspoken Words Android audit, Android build env doc, synthetic Ren'Py
  pilot, PC installer, Android install methods, compatibility diagnostic module,
  docs/installation + docs/android + docs/reports.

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
- Distribution model: free French translation files only (no APKs).

## Dependencies

- Authorization -> import into private repo -> pilot on real game.

## Tests

- 167 passed, 2 skipped (pytest, Python 3.14.6).

## Last commit

- 7b5155d (phase 16 - PC + Android chain finalization) on branch `phase8-final-integration`.

## Last backup

- None additional (Git history on origin).

## Next concrete action

- Owner sends the 21 adapted DRAFT requests via developers' preferred channels,
  then records responses in CONTACT_TRACKER.md.
- No authorization received yet for any game; all legal statuses remain
  AUTORISATION NECESSAIRE.
- No translation of proprietary content may begin without written permission.
