# PC translation pack format (standard)

## Location in the game

A PC Ren'Py translation pack is installed under:

    game/tl/french/

Ren'Py discovers and loads `game/tl/french/` automatically when the language
"French" (or the configured default) is selected.

## Contents of a pack

    game-id/pc/french/
      *.rpy                 # translated Ren'Py scripts (tl blocks)
      *.rpyc / *.rpyo       # optional: compiled bytecode (only if shipped)
      zz_menu_filter.rpy    # generated menu-choice filter (pipeline phase 6)
      manifest.json         # pack manifest (see below)
      INSTALL.md            # short install note (optional, duplicated as INSTALL_PC.md)

## File types

- `.rpy`: source translation files produced by the pipeline (`native-build`).
  These are the canonical, reviewable artifacts.
- `.rpyc`/`.rpyo`: compiled bytecode. Shipped only when the target Ren'Py
  version is known and verified; otherwise the player's engine compiles `.rpy`
  on first run.
- `zz_menu_filter.rpy`: required for menu choices to be translated (phase 6).

## Manifest (manifest.json) — PC

```json
{
  "game_id": "01-Artifice",
  "game_version": "0.1",
  "pack_language": "french",
  "pack_version": "1.0.0",
  "pipeline_version": "phase10",
  "renpy_min": "8.0",
  "renpy_max": "8.5",
  "files": [
    { "path": "french/script.rpy", "sha256": "..." }
  ],
  "install": "copy french/ into game/tl/french/",
  "uninstall": "delete game/tl/french/"
}
```

Fields:
- `game_id`: stable game identifier (from games/games_index.json).
- `game_version`: target game version the pack was built against.
- `pack_language`: always "french" for this project.
- `pack_version`: semantic version of the pack.
- `pipeline_version`: pipeline phase that produced it.
- `renpy_min`/`renpy_max`: supported Ren'Py SDK range (to be confirmed).
- `files`: list of shipped files with SHA-256 for integrity.
- `install`/`uninstall`: human-readable instructions.

## Install (player)

1. Own a legitimate copy of the game.
2. Back up the game folder.
3. Copy the `french/` folder into `game/tl/french/`.
4. Launch the game; select French in preferences (or set as default).

## Uninstall (player)

1. Delete `game/tl/french/`.
2. (Optional) remove the entry from `game/tl/` if empty.

## Notes

- Packs contain only French translation files; no original scripts, assets or
  binaries are redistributed.
- SHA-256 manifest enables verification and reproducibility.
- Compiled bytecode is optional and version-sensitive; prefer `.rpy` when the
  target Ren'Py version is unknown.
