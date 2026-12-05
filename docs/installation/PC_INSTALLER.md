# PC installer — documentation

Script: `samples/pc-installation/installer.py`

## Commands

- `install --pack <pack_dir> --game <game_dir>`: back up existing
  `game/tl/french` (to `game/tl/french.bak`), copy the pack, verify hashes.
- `uninstall --game <game_dir>`: remove `game/tl/french`, restore backup if
  present.
- `verify --pack <pack_dir> --game <game_dir>`: verify all manifest files
  present with matching SHA-256.
- `update --pack <pack_dir> --game <game_dir>`: uninstall then install.

## Safety

- Never overwrites without backing up first.
- Only copies French translation files; never touches original scripts.
- Verifies SHA-256 from the pack manifest.
- Synthetic test only: verified on `samples/android-pilot/renpy-project`.

## Tested

- Install: OK (backup created, files copied, hash verified).
- Verify: OK.
- Uninstall: OK (original restored).
- Ren'Py lint on synthetic project: passed.
