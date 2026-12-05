# Phase 14 report — Adaptation of authorization requests to the community model

## Scope

Adapted the 21 authorization request drafts to the final distribution model:
free French translation files only. No sale, no modified APKs, no
redistribution of original APKs or assets. No message sent, no developer
contacted, no proprietary content imported, no translation started. All drafts
remain DRAFT.

## Deliverables

- `docs/permission_requests/01-Artifice.md` … `21-Vaniar.md` (21 files) rewritten
  with the community non-commercial model and the new permission set A-I.
- `docs/permission_requests/TEMPLATE.md` updated to match the new model.
- `docs/permission_requests/CONTACT_TRACKER.md` updated with distinct permission
  columns (A, B, C, D, E, G, H, I), all NON.
- `docs/COMMUNITY_TRANSLATION_POLICY.md` created.
- `reports/PHASE14_REPORT.md` (this file).
- `PROJECT-AUTONOMY-STATUS.md` updated.

## New permission set (A-I)

A. Extraction of the texts/scripts needed for translation.
B. Temporary and private storage of the scripts in our work infrastructure.
C. Modification of the scripts solely to produce French translations.
D. Use of AI-assisted translation tools.
E. Access to the files by authorized collaborators.
F. Retention of the work files for the duration of the project.
G. Free publication of only the French files needed to install the translation.
H. Authorization for players to download and install those files on their own
   copy of the game.
I. Possibility for the developer to retrieve and officially integrate the
   translations.

APK distribution is no longer requested (abandoned).

## Distinctions preserved

- Personal translation authorization (A-C) is distinct from private storage (B, F)
  and from public distribution of French files (G, H).
- A community invitation to translate is never treated as blanket authorization.
- All games remain AUTORISATION NECESSAIRE until written proof is recorded.

## Personalization preserved

- Public invitations noted for Artifice, ORIGIN, Under Your Spell (not treated as
  authorization).
- Engine mismatch noted for Phoenixes (Godot, not Ren'Py).
- Existing French translation protected for Unspoken Words.
- Downloader-only APK noted for Eden.
- Academic context noted for Finding Mia.
- Existing community translations noted where relevant (Astreon, Dawnfall).

## Verification

- 21 drafts verified: correct developer/game, links present, DRAFT status,
  placeholders {YOUR_NAME}/{CONTACT} present, legal status AUTORISATION
  NECESSAIRE, new A-I present, no "modified APK" request remaining.
- COMMUNITY_TRANSLATION_POLICY.md created.
- CONTACT_TRACKER.md: 21 rows, all READY_TO_SEND, all permission columns NON.
- Tests: 167 passed, 2 skipped.
- git diff / git status reviewed; no proprietary content committed.

## Remaining issues

- No written authorization received for any game.
- Private companion repo not yet created (no gh/token); manual via web UI.
- APK distribution abandoned; no replacement deliverable beyond French files.
