# Phase 11 report — Private storage preparation and rights audit of the 21 games

## 1. Rights audit (individual)

All 21 games were examined individually via their official distribution pages
(itch.io / Patreon / SubscribeStar / Boosty / official sites). For each game:
developer, publisher, official site, distribution page, license/TOS, modification
and translation permission, redistribution conditions, and storage/sharing
restrictions were recorded. Full detail in `games/rights_audit.json`.

Result: **no game carries an explicit license or written authorization permitting
storage, modification, translation or redistribution of its proprietary scripts
in a (private or public) repository.** Two developers (Duve for Artifice,
GeziOne for ORIGIN) explicitly invite translators, and Shady Characters accepts
volunteer translators via Discord, but none grant storage/redistribution rights
in writing.

Therefore every game is classified as **AUTORISATION NECESSAIRE**. No game is
`AUTORISE`, none is `INTERDIT`, none remains `DROITS INCONNUS` (developer and
distribution page identified for all 21, including Phoenixes which is Godot-based
and excluded from the Ren'Py pipeline).

Summary table:

| # | Game | Developer | Status |
|---|---|---|---|
| 01 | Artifice | Duve (Duve Studio) | AUTORISATION NECESSAIRE (translation invited) |
| 02 | Astreon | NoGlory | AUTORISATION NECESSAIRE |
| 03 | Clown Squad | NoGlory | AUTORISATION NECESSAIRE |
| 04 | F60 Collection | BezdarGames | AUTORISATION NECESSAIRE |
| 05 | Lens Lust | Dreamveil | AUTORISATION NECESSAIRE |
| 06 | Leviathan | Mr. Ovis | AUTORISATION NECESSAIRE |
| 07 | Unspoken Words | Patrican | AUTORISATION NECESSAIRE (existing FR untouched) |
| 08 | Bound by Blood | PerssonTM | AUTORISATION NECESSAIRE |
| 09 | Correctional Church | Chibisstudio | AUTORISATION NECESSAIRE |
| 10 | Cross Realms | DuskDuck | AUTORISATION NECESSAIRE |
| 11 | Dawnfall | Zebual | AUTORISATION NECESSAIRE |
| 12 | Eden (Downloader) | FnBProductions | AUTORISATION NECESSAIRE (APK is downloader only) |
| 13 | Finding Mia | Nina Hanau (univ. project) | AUTORISATION NECESSAIRE |
| 14 | Mayfly | JasonTon | AUTORISATION NECESSAIRE |
| 15 | New Horizon | KawaiiSukebe (KS) | AUTORISATION NECESSAIRE |
| 16 | ORIGIN | GeziOne | AUTORISATION NECESSAIRE (translation invited) |
| 17 | Phoenixes | NoMeme (Godot) | AUTORISATION NECESSAIRE (not Ren'Py) |
| 18 | Sicae | NiiChan | AUTORISATION NECESSAIRE |
| 19 | The Darkness Within | MisheruMaxis | AUTORISATION NECESSAIRE |
| 20 | Under Your Spell | Shady Characters | AUTORISATION NECESSAIRE |
| 21 | Vaniar | UAB Productions | AUTORISATION NECESSAIRE |

Sources and proof are recorded per game in `games/rights_audit.json` (field `sources`).

## 2. Private companion repository

Proposed name: `Translation-RenPy-Games-Private`.

Template created locally at `private_repo_template/` with the following layout:
- `games/`, `sources/`, `configs/`, `translations/fr/`, `skip_inventories/`,
  `validation_reports/`, `manifests/`, `docs/`, `README.md`.

Rules enforced by template README:
- Only files with rights status `AUTORISE` may be stored.
- No APKs, no original archives, no proprietary assets beyond authorized
  `.rpy` text.
- No secrets or API keys.
- Every file listed in `manifests/` with SHA-256.
- No automatic merges; changes arrive via dedicated branches.

Creation procedure documented in `docs/PRIVATE_REPO_CREATION.md`. The actual
GitHub repository has NOT been created yet (no `gh` CLI / token available);
the owner must create it through the web interface.

## 3. Agent connection

Documented in `docs/AGENT_WORKFLOW.md`:
- Agent PC: extraction, SHA-256 verification, deposit of authorized files,
  retrieval of translations, verification and integration.
- Agent Translator: retrieval of authorized files, pipeline use, Translation
  Skip, batch translation, validation, deposit on dedicated branches.
- Hand-off via branches `import/<game>/<batch>` and `translation/<game>/<batch>`.

Responsibilities are not mixed.

## 4. Security

- No proprietary file imported without authorization (`AUTORISE`).
- No APKs included in the template.
- No secrets or API keys.
- Original sources not modified.
- No backups deleted.
- No mass translation launched.
- Unresolved games remain blocked.

## 5. Next recommended step

1. Obtain written authorization from each developer (contact via itch.io /
   Patreon / Discord), starting with Artifice and ORIGIN (translation invited).
2. Once a game is `AUTORISE`, import its authorized `.rpy` sources into the
   private companion repository via the PC agent.
3. Run the pilot workflow (scan -> translate -> validate -> skip -> generate ->
   check) on that game, on a dedicated branch, without mass translation.
4. Keep `main` of both repositories stable; merge only after verification.