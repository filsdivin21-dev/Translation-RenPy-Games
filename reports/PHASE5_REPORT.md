# Phase 5 — validation avec le véritable moteur Ren'Py

Jeu pilote : `07-UnspokenWords` (« Unspoken Words », `com.patrican.uw`, version source `0.1-demoSC`).
Aucune traduction n'a été produite ni modifiée pendant cette phase : seul le **conteneur** des
traductions existantes a été corrigé là où le moteur le refusait.

Verdict : **NO-GO pour la reconstruction de l'APK en l'état**, GO pour la suite une fois trois
conditions remplies (section 9).

---

## 1. SDK utilisé

| Élément | Valeur |
| --- | --- |
| Version exigée par le jeu | `game/script_version.txt` = `(8, 5, 1)` |
| Version utilisée | **Ren'Py 8.5.1** (`8.5.1.25123106`) |
| Source | `https://www.renpy.org/dl/8.5.1/renpy-8.5.1-sdk.zip` (officielle) |
| Répertoire isolé | `C:\Users\Administrateur\Desktop\rnpy-sdk-8.5.1-isolated\renpy-8.5.1-sdk` (350 Mo) |
| SDK de la phase 4 | `renpy-8.5.3-sdk` de `Project Translator Py3` — **non modifié**, non réutilisé |

La phase 4 avait pris 8.5.3 comme référence. Le jeu a en réalité été construit avec **8.5.1** :
c'est cette version qui a été téléchargée, et c'est elle qui produit le lint et les identifiants
de référence ci-dessous. Le Python embarqué est 3.12.7.

## 2. Preuve d'intégrité du SDK

1. **Empreinte officielle** : `sha256(renpy-8.5.1-sdk.zip)` =
   `2a46584405fde8ffa9c1d1cac8623ba7b6193ebbf90f0cb8d4f586cfb74cfef7`, identique à la valeur
   publiée dans `https://www.renpy.org/dl/8.5.1/checksums.txt` (relevé : `logs/sdk_zip.sha256`,
   `logs/sdk_checksums_official.txt`).
2. **Archive saine** : `unzip -t` → « No errors detected in compressed data » (CRC de chaque
   entrée vérifié) : `logs/sdk_unzip_test.log`.
3. **Interpréteur fonctionnel** : `lib/py3-windows-x86_64/python.exe` démarre sans erreur,
   `sys.prefix` pointe bien dans le SDK (pas de préfixe figé comme dans le SDK 8.5.3) :
   `logs/sdk_interpreter.txt`.
4. **Version cohérente** : `renpy/vc_version.py` → `8.5.1.25123106`, et la bannière du lint
   générée par le moteur affiche `Ren'Py 8.5.1.25123106`.

## 3. Récupération du travail

- **Sources** : `C:\Users\Administrateur\Downloads\Translation-RenPy-Games\07-UnspokenWords`
  (`original/` = payload APK, `decompiled/` = 65 `.rpy`, `files_sha256.json`).
- **APK d'origine** : `Downloads\Ren'Py Games\com.patrican.uw-0-1780771514-release.apk`
  (182 193 292 octets, SHA-256 vérifié, **lu en lecture seule**, jamais modifié).
- La décompilation ne contenait que des scripts (1,3 Mo) : les images, sons et polices
  n'avaient jamais été extraits. Un projet exécutable a donc été reconstitué dans
  `out/phase5_validation/` par `build_validation_tree.py` :
  **648 fichiers d'assets + 65 scripts = 713 fichiers** dans `baseline/game/`, copiés à
  l'identique dans `french/game/` plus `tl/french` (**733 fichiers**).
  Les `.rpyc`/`.rpyb`/`cache` de l'APK ne sont pas copiés (les `.rpy` font foi).
- **Traductions françaises** : reprises telles quelles depuis la livraison de la phase 4
  (`out/phase4_unspoken/game/tl/french`), **20 fichiers, 102 571 octets**, copiés dans
  `french/game/tl/french`. Empreintes SHA-256 des 20 fichiers dans
  `out/phase5_validation/delivery_check.json`.
- **Correspondance avec les sources** (`verify_delivery.py`, sortie `delivery_check.json`) :
  24 fichiers `.rpy` hors `tl/`, **21** portent au moins une unité, **20** ont un fichier de
  traduction, **0 fichier avec du texte sans traduction**. Les 4 sans fichier de traduction
  (`gui.rpy`, `ui/definitions.rpy`, `ui/styles.rpy`, `ui/transforms.rpy`) n'ont aucun texte
  traduisible (leurs 45 unités sont des valeurs de style).

## 4. Résultat du lint moteur

Commande : `renpy-8.5.1-sdk/lib/py3-windows-x86_64/python.exe renpy.py <projet> lint`
(journaux complets : `logs/lint_baseline.stdout.txt`, `logs/lint_french.stdout.txt`,
`logs/lint_french_fixed.stdout.txt`).

Une base de comparaison a été créée (`baseline/` = même arbre **sans** `tl/french`), afin de
distinguer les défauts du jeu de ceux de la traduction.

### 4.1 Ce que le lint a trouvé dans la livraison de la phase 4

Deux défauts réels, invisibles pour le validateur Python du pipeline :

1. **7 exceptions « A translation for "X" already exists »** — sept chaînes (`History`,
   `Save Game`, `Load Game`, `Credits`, `Gallery`, `CLOSE`, `Settings`) étaient définies dans
   deux fichiers `tl/french` différents. Ren'Py lève une exception non rattrapée : le jeu
   s'arrêtait sur un écran d'erreur dès le démarrage.
2. **11 blocs `translate french episode1_*` orphelins** — les textes de menus avaient été
   écrits comme des blocs de dialogue. Le moteur ne génère **aucun** identifiant de menu pour
   ce jeu (son propre catalogue `renpy translate french` compte 481 blocs, tous du dialogue) :
   ces blocs n'étaient jamais appliqués.

### 4.2 Corrections apportées (conteneur uniquement)

- `renpy_pipeline/nativegen.py` : les unités de type `menu` ne produisent plus de blocs
  `translate <lang> <id>` ; seules les répliques (`say`) en produisent.
- `build_french.py` : les textes de menus passent par les entrées `strings` (comportement exact
  du moteur, vérifié sur `the_question` du SDK : ses menus sortent en `old`/`new`), et les
  doublons inter-fichiers sont supprimés (première définition conservée, texte identique).
- **Aucun texte français n'a changé** : contrôle automatique sur l'arbre avant/après —
  0 chaîne perdue, 0 chaîne retraduite, ensemble des textes français identique
  (`out/phase5_validation/tl_before_fix_strings.json` conservé pour comparaison).
  Résultat : 481 blocs + 229 entrées `strings` (contre 492 blocs + 220 entrées).

### 4.3 Lint après correction

| | Baseline (sans français) | Français livré |
| --- | --- | --- |
| Erreurs / exceptions | 0 | **0** |
| Avertissements | 2 | **2** (identiques) |
| Traductions orphelines | vietnamien (476, préexistant) | vietnamien (476, préexistant) — **0 en français** |
| Blocs de dialogue trouvés par le moteur | 481 | **481** (traduction française) |

Les deux avertissements sont antérieurs à la traduction et présents à l'identique dans la base :
`game/script.rpy:151 'grab.mp3' is not loadable` (le son n'existe pas dans l'APK d'origine : seul
`gui/p/emoji/grab.png` est livré) et `game/ui/styles.rpy:3 define gui.accent_color already
defined at game/gui.rpy:28` (artefact de décompilation). Le vietnamien livré dans l'APK contient
476 blocs orphelins : défaut du jeu, hors périmètre.

### 4.4 Contrôle croisé des identifiants (`compare_catalogue.py`)

Le moteur a généré son propre catalogue `tl/french` à partir des mêmes sources :

- **481 identifiants attendus, 481 présents, 481 identiques** — 0 manquant, 0 en trop.
- 532 chaînes attendues par le moteur dans le catalogue global, dont **319 provenant de
  `renpy/common`** (menus du moteur, jamais traduits ici) ; 7 chaînes de notre livraison ne sont
  pas dans le catalogue (`Chinese`, `English`, noms de crédits, `LOCKED`, `PATRICAN`,
  `Shift+A`, `vegasman2000`) : elles sont inertes, sans effet ni erreur.

## 5. Résultat des tests automatisés

| Contrôle | Résultat |
| --- | --- |
| `python -m pytest` | **141 passed, 2 skipped** (les 2 sautés exigent un SDK par variable `RENPY_SDK`) |
| `validate` du pipeline (667 paires) | 0 erreur, 41 avertissements (`IDENTICAL`) |
| `check` de l'arbre `tl/french` | 0 erreur, 76 avertissements (`IDENTICAL`) |
| `check_language_configuration` | 0 erreur, 0 avertissement |
| Comparaison des blocs au catalogue moteur | 481/481 identifiants identiques |
| Doublons `strings` inter-fichiers | 0 (7 supprimés) |
| Textes français modifiés | 0 |

Les avertissements `IDENTICAL` sont des textes volontairement identiques (noms propres,
ponctuation « … », interjections, `%d.%m %H:%M`).

## 6. Résultat du lancement réel

Le rendu hors écran n'est pas possible sur cette machine : les pilotes vidéo factices de SDL
(`dummy`, `offscreen`) n'obtiennent aucun contexte OpenGL et le moteur reste bloqué dans
l'initialisation du moteur logiciel (`log.txt` s'arrête à « Initializing sw renderer: »).
Le jeu a donc été lancé **une fois par exécution dans une vraie fenêtre**, piloté par un
fichier de test (`driver.rpy`, présent uniquement dans `french_run/`, jamais dans la
livraison) qui force le français, répond aux écrans d'avertissement et aux saisies de nom,
active l'avance rapide et quitte seul. **Aucune frappe ni clic n'a été envoyé à votre clavier
ou à votre souris.**

| Exécution | Résultat |
| --- | --- |
| Démarrage normal (90 s) | 23 répliques affichées, toutes en français (`p5_run.log`) : « Aiden ! Lève-toi pour le petit-déjeuner. Ça va refroidir. », « Oh, nous avons un adulte accompli à la maison ! »… |
| Captures | `french_run/p5_frame_2.png`, `p5_frame_3.png` : boîte de dialogue, nom du personnage, barre de menu rapide **en français** (`RETOUR · HISTORIQUE · AVANCE · AUTO · SAUV. RAPIDE · CHARG. RAPIDE · PRÉFÉRENCES`) |
| `--warp script.rpy:281` (menu du téléphone) | menu atteint et instancié ; journal `MENU 01 phone [...]` ; `renpy.translate_string` renvoie bien « Le train est tombé en panne » |
| Aucune erreur | 0 exception, 0 `traceback.txt`, chargement des scripts et des images de l'APK sans incident |

**Caractères français et polices** : les accents apparaissent correctement dans la boîte de
dialogue et dans la barre de menu rapide (Montserrat du jeu) — visible sur les captures.
**Transitions et enchaînement des scènes** : les `scene … with dissolve` du début s'exécutent
sans erreur pendant l'exécution.

### 6.1 Limite trouvée sur les menus

Les textes de choix restent **en anglais** à l'écran. Cause identifiée dans le moteur 8.5.1 :
`renpy/ast.py` (`Menu.execute`) transmet les libellés bruts, et seule la fonction
`config.say_menu_text_filter` peut les traduire ; ce jeu ne l'active pas, et son catalogue
moteur ne contient aucun bloc de menu. La chaîne est bien dans notre magasin de chaînes
(`renpy.translate_string` la traduit), elle n'est simplement jamais appliquée.

Test de confirmation (`french_menu/`, copie de test) : avec
`init python: config.say_menu_text_filter = renpy.translate_string`, le même menu s'affiche en
français — capture `french_menu/menu_with_filter.png` : « Je suis proche… », « Le train est
tombé en panne », « Attends-moi, minou ;) ».

Cette ligne est un **changement de comportement du jeu** (elle s'applique à toutes les langues,
y compris la langue source) : elle n'a pas été ajoutée à la livraison. Décision à prendre avant
la phase 6 (voir 9).

## 7. Problèmes rencontrés et corrections

| Problème | Cause | Traitement |
| --- | --- | --- |
| SDK 8.5.3 inutilisable (phase 4) | interpréteur au préfixe figé + stdlib absente + sources amputées | non réparé : téléchargement du SDK **officiel 8.5.1** dans un répertoire neuf |
| Version 8.5.3 ≠ version du jeu | hypothèse de la phase 4 | `script_version.txt` = 8.5.1 → 8.5.1 retenu |
| Projet injouable au départ | décompilation sans assets | assets réextraits de l'APK (lecture seule) |
| 7 exceptions au démarrage | doublons `strings` inter-fichiers | déduplication + correction du générateur |
| 11 blocs orphelins | menus écrits comme blocs de dialogue | menus basculés en `strings` |
| `tl/None` provoquait des centaines d'exceptions | l'APK contient à la fois `common.rpym` et son `common.rpyc` décompilé | répertoire `tl/None` retiré des arbres de test (artefact de décompilation, pas une traduction) |
| Avertissement `grab.mp3` | son absent de l'APK d'origine | conservé tel quel (défaut du jeu, non introduit ici) |
| Lancement sans écran impossible | pas de contexte GL en mode factice | exécution en fenêtre réelle, sans interaction |
| `--warp` plante sur le menu téléphone (`current_contact` vaut `None`) | le warp saute l'initialisation des variables | artefact de test ; le même warp échouerait sur le jeu d'origine |

## 8. État de préparation à la compilation Android

Diagnostic seulement ; **aucune clé, aucun keystore, aucun APK n'a été touché**.

| Élément | État |
| --- | --- |
| Version Ren'Py pour compiler | 8.5.1 = version du jeu ✔ |
| RAPT (outils Android de Ren'Py) | **absent** : le SDK 8.5.1 est livré sans `rapt/` ; il faut `renpy-8.5.1-rapt.zip` (65 Mo) + `renpy-8.5.1-renios.zip` (124 Mo) |
| Android SDK / build-tools / NDK | **absent** : ni `ANDROID_HOME`, ni `sdkmanager`, ni `adb`, ni `gradle` sur la machine |
| Java | Java 26 (`javac` 26) sur le PATH ; RAPT attend un JDK 17 — un JDK 17 (Adoptium) est présent dans `AppData\Local\Programs\Eclipse Adoptium\jdk-17.0.21.10002-hotspot` |
| Keystore du projet | **absent** ; seul `~/.android/debug.keystore` (clé de débogage Android standard) existe — la clé de signature du jeu n'est pas sur cette machine |
| Espace disque | 19 Go libres (SDK 350 Mo + RAPT 190 Mo + Android SDK ~ 3 Go : suffisant) |

Ce qu'il faudra installer : RAPT + RENIOS dans le SDK isolé, `cmdline-tools` + `platform-tools`
+ `platforms;android-3x` + `build-tools` + `ndk;2x`, et pointer `JAVA_HOME` sur le JDK 17. La
signature demandera la clé du projet, que je ne détiens pas.

## 9. Verdict

**NO-GO pour la reconstruction de l'APK en l'état**, pour trois raisons vérifiées :

1. l'outillage Android est absent (section 8) ;
2. une décision vous revient sur les menus : ajouter ou non
   `config.say_menu_text_filter = renpy.translate_string` — sans elle les choix de menu restent
   en anglais (preuve et correctif dans 6.1) ;
3. la clé de signature du projet n'est pas sur cette machine, et je ne touche pas aux clés.

**GO en revanche pour considérer la traduction comme validée par le moteur** : lint identique à
la base sans français, 0 exception, 481/481 identifiants confirmés par le catalogue du moteur,
jeu lancé avec dialogues et interface en français, défauts trouvés et corrigés sans modifier un
seul texte.

Prochaine étape logique (phase 6) : trancher la question des menus, puis installer RAPT et
l'outillage Android pour produire un APK **debug** signé avec la clé de débogage, sans toucher à
la clé de production.

## Fichiers produits

- `out/phase5_validation/build_validation_tree.py`, `verify_delivery.py`,
  `compare_catalogue.py`, `driver.rpy` (outillage de validation, hors livraison).
- `out/phase5_validation/baseline/`, `french/`, `catalogue/`, `french_run/`, `french_menu/`,
  `tl_before_fix/` (arbres de travail, `out/` est ignoré par git).
- `out/phase5_validation/logs/` : 8 journaux (lint, exécution, intégrité SDK) + journaux de
  références.
- `out/phase5_validation/{tree_manifest.json, delivery_check.json, catalogue_compare.json,
  tl_before_fix_strings.json}` : manifestes SHA-256 et comparaisons.
- `out/phase5_validation/french_run/p5_frame_2.png`, `p5_frame_3.png`,
  `french_menu/menu_with_filter.png` : captures du jeu en français.
