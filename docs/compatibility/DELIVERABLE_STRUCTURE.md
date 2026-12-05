# Deliverable structure

Target layout for published translation packs (documentation only; no packs are
created without authorization and real translated content):

    translations/
      <game-id>/
        pc/
          french/
            *.rpy
            *.rpyc (optional)
            zz_menu_filter.rpy
            manifest.json
        android/
          french/
            *.rpy
            *.rpyc (optional)
            zz_menu_filter.rpy
            manifest.json
        manifest.json          # top-level pack manifest
        INSTALL_PC.md
        INSTALL_ANDROID.md

Rules:
- `<game-id>` uses the stable id from `games/games_index.json`
  (e.g. `01-Artifice`).
- `pc/` and `android/` hold platform-specific French packs.
- `manifest.json` (top-level) aggregates both platforms and the pack version.
- `INSTALL_PC.md` / `INSTALL_ANDROID.md` are player-facing instructions.
- No proprietary scripts, assets or APKs are included. Only French translation
  files and manifests.
- No fake packs are created: this structure is documentation until a game is
  authorized and translated.
- File names and hashes are recorded in the manifest for integrity.

## Top-level manifest (manifest.json)

```json
{
  "game_id": "01-Artifice",
  "game_version": "0.1",
  "pack_language": "french",
  "pack_version": "1.0.0",
  "platforms": ["pc", "android"],
  "pc_manifest": "pc/french/manifest.json",
  "android_manifest": "android/french/manifest.json",
  "created_by": "Translation-RenPy-Games",
  "license": "see COMMUNITY_TRANSLATION_POLICY.md"
}
```
