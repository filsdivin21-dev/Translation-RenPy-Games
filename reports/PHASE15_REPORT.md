# Phase 15 report — PC / Android dual compatibility preparation

## Scope

Prepared the compatibility matrix, standard pack formats (PC and Android), and
the deliverable structure for French translation packs. No proprietary content
was extracted, no packs were created, no messages sent, no translations started.

## Deliverables

- `docs/compatibility/PC_ANDROID_MATRIX.md` — matrix for all 21 games (engine,
  Ren'Py SDK unknown, PC/Android format, source/compiled, external tl loading,
  known difficulties, planned install method).
- `docs/compatibility/PC_PACK_FORMAT.md` — standard PC pack (game/tl/french/).
- `docs/compatibility/ANDROID_PACK_FORMAT.md` — Android options A/B/C study,
  never distribute modified APK.
- `docs/compatibility/DELIVERABLE_STRUCTURE.md` — target layout for packs.
- `translations/README.md` — reserved directory for future packs.
- `docs/permission_requests/CONTACT_TRACKER.md` — added permission F column and
  Phase 15 distinctions (C vs H vs G).
- `reports/PHASE15_REPORT.md` (this file).
- `PROJECT-AUTONOMY-STATUS.md` updated.

## Key decisions

- Distribution model remains free French translation files only; no APKs.
- PC pack is a `game/tl/french/` folder of `.rpy` (+ optional bytecode) +
  manifest + zz_menu_filter.
- Android: three options studied (external loading, accessible install,
  local application by the player). Option C (local APK modification) is a
  last resort, performed by the player on their own copy; never distributed.
- Phoenixes (Godot) is out of scope of the Ren'Py pipeline.
- Eden (downloader APK) has limited extraction scope.
- Ren'Py SDK versions are not recorded in manifests; to be confirmed only
  during an authorized import.

## Verification

- 21 games covered in the matrix.
- No fake packs created (translations/ contains only README.md).
- Tests: 167 passed, 2 skipped.
- git diff / git status reviewed; no proprietary content committed.

## Remaining issues

- No authorization received for any game.
- Ren'Py SDK versions unknown for all games.
- Android install feasibility (options A/B) unverified on real devices.
- Private companion repo not yet created.
