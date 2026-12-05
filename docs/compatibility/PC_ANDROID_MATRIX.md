# PC / Android compatibility matrix

Scope: 21 inventoried games. Information comes only from the existing manifests
(`games/*/manifest.json`), `games/games_index.json`, `games/rights_audit.json`
and public Ren'Py documentation. No proprietary content was extracted for this
document. Ren'Py SDK versions are **not recorded** in the manifests and are listed
as unknown.

Legend:
- Engine: game engine.
- Ren'Py SDK: version of the Ren'Py SDK used to build the game (unknown here).
- PC format: how the game is distributed/run on PC.
- Android format: how the game is distributed/run on Android.
- Source/compiled: availability of decompiled scripts.
- External tl loading: whether the engine can load an external translation folder.
- Known difficulties: technical caveats.
- Planned install method: how the French pack will be applied by the player.

| # | Game | Engine | Ren'Py SDK | PC format | Android format | Source / compiled scripts | External translation loading | Known difficulties | Planned install method |
|---|---|---|---|---|---|---|---|---|---|
| 01 | Artifice | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (Artifice-0.1.apk) | 59 .rpy decompiled / 77 files extracted | Ren'Py loads game/tl/french/ automatically if present | none recorded | Copy french/ folder into the player's game/tl/french/ |
| 02 | Astreon | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (Astreon android [0.4.5].apk) | 73 .rpy decompiled / 420 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 03 | ClownSquad | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (ClownSquad [Android] 1080p_3.apk) | 41 .rpy decompiled / 328 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 04 | F60 Collection | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (com.bezdargames.f60collection-1.0.0-1795249597-release.apk) | 149 .rpy decompiled / 183 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 05 | lenslust TH | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (com.lenslust.th-2.3-1778434241-release.apk) | 15 .rpy decompiled / 25 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 06 | Leviathan | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (com.ovis.leviathan-0.4.5-1786819193-release.apk) | 136 .rpy decompiled / 183 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 07 | patrican UW | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (com.patrican.uw-0-1780771514-release.apk) | 65 .rpy decompiled / 75 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 08 | Bound By Blood | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (com.perssontm.boundbyblood-1.0-1782078265-release.apk) | 130 .rpy decompiled / 148 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 09 | Correctional Church | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (correctional.church-0.3-1789196611-release_2.apk) | 23 .rpy decompiled / 32 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 10 | Crossrealm | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (crossrealm.game-0.4.1-1772372576-release.apk) | 63 .rpy decompiled / 123 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 11 | Dawnfall | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (Dawnfall-0.2-android.apk) | 20 .rpy decompiled / 32 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 12 | Eden Ch6 Part 1 (Downloader) | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (EdenCh6Part1_Downloader.apk) | 5 .rpy decompiled / 15 files extracted | Ren'Py loads game/tl/french/ automatically if present | APK is a downloader; game content not embedded. APK downloader : le contenu du jeu n'est pas embarqué.; Aucune traduction française déjà présente.; APK downloader : le contenu du jeu n'est pas embarqué.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 13 | Finding Mia | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (FindingMia-v0.3.apk) | 15 .rpy decompiled / 24 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 14 | Mayfly | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (mayfly.com-0.2.0.1-1737552339-release.apk) | 36 .rpy decompiled / 164 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 15 | New Horizon | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (newhorizon-0.4-android_2.apk) | 72 .rpy decompiled / 82 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 16 | ORIGIN | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (ORIGIN-Android-Chinese.apk) | 25 .rpy decompiled / 42 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 17 | Phoenixes | Godot (not Ren'Py) | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (Phoenixes-v16.0.0_Android_4.apk) | 0 .rpy decompiled / 4748 files extracted | Godot: no Ren'Py tl/ mechanism; needs adapter | Engine mismatch: Godot, not Ren'Py; pipeline not applicable. none recorded | Out of current pipeline scope (Godot); to be defined |
| 18 | Sicae Ep.7 | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (Sicae-Ep.7-android.apk) | 18 .rpy decompiled / 29 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 19 | The Darkness Within | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (TheDarknessWithin-0.1.apk) | 92 .rpy decompiled / 114 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 20 | Under Your Spell | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (Under_Your_Spell-0.5.7-and_2.apk) | 217 .rpy decompiled / 227 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |
| 21 | VANIAR | Ren'Py | not recorded in manifest | Decompiled .rpy scripts (game/*.rpy) + tl/<lang>/ | APK (VANIAR - [0.4.1] - ANDROID.apk) | 50 .rpy decompiled / 59 files extracted | Ren'Py loads game/tl/french/ automatically if present | Aucune traduction française déjà présente.; Aucune traduction française déjà présente. | Copy french/ folder into the player's game/tl/french/ |

## Notes per game (translation context)

- **Artifice** (`01-Artifice`): existing translation languages: None, chinese, french, indonesia, spanish. French already present: yes (11 files). Ren'Py pipeline applicable: yes.
- **Astreon** (`02-Astreon`): existing translation languages: None, chinese, russian. French already present: no. Ren'Py pipeline applicable: yes.
- **ClownSquad** (`03-ClownSquad`): existing translation languages: None, russian, schinese. French already present: no. Ren'Py pipeline applicable: yes.
- **F60 Collection** (`04-F60Collection`): existing translation languages: None, english, russian, schinese. French already present: no. Ren'Py pipeline applicable: yes.
- **lenslust TH** (`05-LensLust`): existing translation languages: None. French already present: no. Ren'Py pipeline applicable: yes.
- **Leviathan** (`06-Leviathan`): existing translation languages: chinese, portuguese, russian, vietnamese. French already present: no. Ren'Py pipeline applicable: yes.
- **patrican UW** (`07-UnspokenWords`): existing translation languages: None, chinese, vietnamese. French already present: no. Ren'Py pipeline applicable: yes.
- **Bound By Blood** (`08-BoundByBlood`): existing translation languages: None, chinese. French already present: no. Ren'Py pipeline applicable: yes.
- **Correctional Church** (`09-CorrectionalChurch`): existing translation languages: None, chinese, english, indonesian. French already present: no. Ren'Py pipeline applicable: yes.
- **Crossrealm** (`10-Crossrealm`): existing translation languages: schinese, turkish. French already present: no. Ren'Py pipeline applicable: yes.
- **Dawnfall** (`11-Dawnfall`): existing translation languages: None. French already present: no. Ren'Py pipeline applicable: yes.
- **Eden Ch6 Part 1 (Downloader)** (`12-EdenCh6Part1`): existing translation languages: None. French already present: no. Ren'Py pipeline applicable: yes.
- **Finding Mia** (`13-FindingMia`): existing translation languages: None. French already present: no. Ren'Py pipeline applicable: yes.
- **Mayfly** (`14-Mayfly`): existing translation languages: English, None, TraditionalChinese, russian. French already present: no. Ren'Py pipeline applicable: yes.
- **New Horizon** (`15-NewHorizon`): existing translation languages: None, german, schinese, spanish, tchinese. French already present: no. Ren'Py pipeline applicable: yes.
- **ORIGIN** (`16-ORIGIN`): existing translation languages: None. French already present: no. Ren'Py pipeline applicable: yes.
- **Phoenixes** (`17-Phoenixes`): existing translation languages: none. French already present: no. Ren'Py pipeline applicable: no.
- **Sicae Ep.7** (`18-Sicae`): existing translation languages: None. French already present: no. Ren'Py pipeline applicable: yes.
- **The Darkness Within** (`19-TheDarknessWithin`): existing translation languages: None, chinese, vietnamese. French already present: no. Ren'Py pipeline applicable: yes.
- **Under Your Spell** (`20-UnderYourSpell`): existing translation languages: Brazilian, Chinese, None, Russian, Spanish, Spellcheck. French already present: no. Ren'Py pipeline applicable: yes.
- **VANIAR** (`21-VANIAR`): existing translation languages: None. French already present: no. Ren'Py pipeline applicable: yes.

## Common technical notes

- Ren'Py translation packs live under `game/tl/<language>/` and are loaded
  automatically when the language is selected or set as default.
- On Android, Ren'Py runs from the APK's asset/data directory; a translation
  pack can be applied only if the files are placed where the engine reads
  `tl/` (see Phase 15 install options A/B/C).
- Phoenixes is built with Godot and is out of scope of the Ren'Py pipeline.
- Eden's APK is a downloader; game content is not embedded, so extraction
  scope is limited.
- No Ren'Py SDK version is recorded in the manifests; it must be confirmed from
  the game's own metadata when (and only when) an authorized import occurs.
