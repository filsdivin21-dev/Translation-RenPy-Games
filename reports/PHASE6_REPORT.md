# Phase 6 — filtre de traduction des menus (`config.say_menu_text_filter`)

Mission technique, sans modification d'aucun texte traduit : intégrer
`config.say_menu_text_filter = renpy.translate_string` dans la livraison
française du jeu pilote `07-UnspokenWords`, puis le vérifier sur le moteur réel.

Aucun APK n'a été reconstruit, aucune PR n'a été fusionnée, aucun contenu
propriétaire n'a été publié. Aucune clé de signature n'a été touchée.

## 1. Pourquoi un filtre est nécessaire

`renpy.ast.Menu.execute` passe les libellés de menu aux écrans de choix **sans
traduction** ; il n'applique que `config.say_menu_text_filter` (ast.py:1786 en
8.5.1). Les entrées `translate french strings:` n'atteignent donc jamais un
menu. C'est la cause exacte du symptôme « dialogues en français, choix en
anglais » observé en phase 5.

## 2. Ce qui a été ajouté au pipeline

`renpy_pipeline/generate.py` :

* `MENU_FILTER_FILENAME = "zz_menu_filter.rpy"` ;
* `menu_filter_source(language)` — source du fichier généré ;
* `write_menu_filter(language, out_dir, layout=..., overwrite=False)` — écrit
  `tl/<langue>/zz_menu_filter.rpy`.

Le fichier généré pour `french` :

```renpy
init 999 python:
    if config.say_menu_text_filter is None:
        def _renpy_pipeline_menu_filter(text):
            if not isinstance(text, str):
                return text
            translated = renpy.translate_string(text)
            # Some shipped catalogues hold empty entries: keep the source
            # text rather than rendering an empty choice.
            if not translated or not translated.strip():
                return text
            return translated
        config.say_menu_text_filter = _renpy_pipeline_menu_filter
```

Trois propriétés voulues :

1. **Aucune régression de priorité** : le filtre n'est installé que si le jeu
   n'en définit pas déjà un (`if ... is None`), à `init 999`, donc après tout
   `init` du jeu.
2. **Repli obligatoire** : certains catalogues livrés contiennent des entrées
   vides ; sans repli, un choix de menu s'affiche **vide** (voir §5).
3. **Placé dans `tl/<langue>/`** : Ren'Py charge tous les fichiers `tl/*/`
   quelle que soit la langue active, et `renpy.translate_string` est l'identité
   quand la langue active n'a pas de traduction pour le texte — la langue
   source n'est donc pas affectée.

`tests/test_generate.py` : 4 tests (source sûre et sans effet de bord sur une
langue non traduite, langue invalide rejetée, écriture layout PC, écriture
layout APK).

## 3. Application à la livraison

`out/phase4_unspoken/build_french.py` appelle désormais
`generate.write_menu_filter(LANG, GAME, overwrite=True)` en fin de génération.

| Contrôle | Résultat |
| --- | --- |
| Fichiers de la livraison avant | 20 |
| Fichiers après | 21 (`+ zz_menu_filter.rpy`) |
| SHA-256 des 20 fichiers existants | **identiques, octet pour octet** (`diff` des manifestes : une seule ligne ajoutée) |
| Contenu traduit modifié | aucun |
| Blocs / `strings` | 481 blocs + 229 `strings`, inchangés |

L'arbre de validation final (`out/phase5_validation/french`) est reconstruit
depuis cette livraison : `diff -r` avec la livraison = identique.

## 4. Vérification sur le moteur (SDK Ren'Py 8.5.1 réel)

Chaque exécution ouvre une fenêtre réelle quelques secondes, pilotée par des
fichiers de test présents **uniquement** dans les copies de validation, sans
aucune entrée clavier ni souris envoyée à la machine.

### 4.1 Français — menus

Journal du parcours (`out/phase5_validation/french/p5_run.log` lors du run) :

```
MENU 01 phone ['Je suis proche...', 'Le train est tombé en panne', 'Attends-moi, minou ;)']
MENU 02 choice ['Lui faire un signe', 'Dire quelque chose']
MENU 03 choice ["J'ai 20 ans.", 'Je suis vieux.', '...']
MENU 04 choice ['Exploser', 'Exploser', 'Exploser']
```

Les 4 menus du jeu s'affichent en français. Captures :

* `out/phase5_validation/final_shots/menu_phone_real_french.png` — **écran
  téléphone d'origine** du jeu (fond, téléphone, 3 boutons) avec
  « Je suis proche… », « Le train est tombé en panne », « Attends-moi, minou ;) » ;
* `out/phase5_validation/final_shots/menu_phone_french.png` — même menu via
  l'écran simplifié du harnais (repli de capture).

### 4.2 Français — dialogues (non-régression)

Les 20 fichiers de traduction étant inchangés au bit près, le texte des
dialogues ne peut pas avoir changé ; le moteur l'a néanmoins re-rendu :

```
SAY 0001 Hm ? {w=1.5}Comment tu connais cette mélodie, Hana ?
```

(warps de test sur `script.rpy:794`, milieu du chapitre). Les 481 blocs sont
toujours présents et le lint donne les mêmes statistiques qu'en phase 5
(4 282 mots, 23 359 caractères).

### 4.3 Anglais — inchangé

`config.language = None` dans le même arbre → les libellés restent
`"I'm close..."`, `"The train broke down"`, `"Wait for me, kitten ;)"` ;
`translate_string` est l'identité et le filtre ne modifie rien.

### 4.4 Autres langues — pas d'effet incorrect

| Langue | Catalogue du jeu | Résultat des menus |
| --- | --- | --- |
| chinois | 481 blocs traduits | libellés chinois via son propre catalogue (« 我快到了…… », « 火车坏了 ») |
| vietnamien | 956 blocs, **0 mot** (traductions vides) | libellés source conservés par le repli |

Le cas vietnamien est le point dur : mesuré sur le moteur,

```
FILTER <function translate_string ...>   CAP caption=''   (×3)   ← renpy.translate_string brut
FILTER <function _renpy_pipeline_menu_filter ...>   CAP caption="I'm close..." (×3)   ← shim du pipeline
```

Autrement dit, `config.say_menu_text_filter = renpy.translate_string` **nu**
viderait les menus dans toute langue dont le catalogue contient des traductions
vides — le vietnamien de ce jeu en est un cas réel. Le repli du pipeline est
donc une condition de sûreté, pas une préférence.

### 4.5 Menus conditionnels et say-in-menu

Vérifiés sur la fixture synthétique `out/phase5_validation/menutest/` (le jeu
pilote n'en contient aucun) : menu conditionnel correct (un seul bouton quand
la condition est fausse, deux sinon) et aucun bouton vide, avec le filtre actif.

### 4.6 Lint

| Arbre | Exceptions | Avertissements | Blocs FR |
| --- | --- | --- | --- |
| `baseline` (sans français) | 0 | 2 préexistants (`grab.mp3`, `gui.accent_color`) | — |
| `french` (livraison + shim) | 0 | les mêmes 2 | 481 blocs, 4 282 mots |

Le warning « Orphan Translations » sur `tl/vietnamese` (471+ entrées) est
préexistant : c'est le catalogue vide livré avec le jeu.

## 5. Incident rencontré pendant la revalidation (et corrigé)

La reconstruction des arbres de validation copiait à la fois
`tl/None/common.rpy` (décompilé du `.rpymc`) et `tl/None/common.rpym`
(livré dans l'APK) : 766 exceptions « A translation for X already exists » au
démarrage, jeu bloqué avant le premier menu. `build_validation_tree.py` exclut
désormais le module livré `tl/None/common.rpym(c)`, conformément à la décision
déjà documentée en phase 5. Après correction : 0 exception dans les deux arbres
et parcours complet.

Le harnais de test a aussi été rendu déterministe : écrans de test en
`init 2000` (ils gagnaient sinon ou perdaient la priorité selon l'ordre de
parsing des fichiers), et journalisation du texte de la réplique courante lue
dans l'AST, car le skip rapide court-circuite le callback de personnage.

## 6. Tests unitaires

`python -m pytest` → **146 passed, 2 skipped** (les 4 tests du shim inclus).

## 7. Limites

* Le rendu hors écran (`SDL_VIDEODRIVER=dummy`, `offscreen`) ne fournit aucun
  contexte OpenGL : chaque vérification visuelle exige une fenêtre réelle de
  quelques secondes.
* Le parcours piloté ne joue pas le jeu de bout en bout : il couvre les 4 menus,
  leurs branches immédiates et un point de dialogue au milieu du chapitre. Le
  texte des 481 blocs est couvert par l'identité binaire de la livraison et par
  le lint, pas par une lecture intégrale à l'écran.
* La capture « écran réel » a été prise à l'instant du menu ; les libellés y
  sont rendus par l'écran du jeu, mais la police/les retours à la ligne n'ont
  pas été contrôlés sur les 4 menus individuellement.
* Aucun APK n'a été produit (hors périmètre de cette mission).

## 8. État

* Livraison française : `out/phase4_unspoken/game/tl/french/` — 21 fichiers,
  dont `zz_menu_filter.rpy` généré.
* Branche : `feat/renpy-pipeline-phase6-menu-filter`.
* Prochaine étape : outillage Android (RAPT/RENIOS + SDK/NDK/gradle + JDK 17)
  pour un APK **debug** signé avec la clé de débogage, toujours sans toucher à
  la clé de production, et après clarification des obligations de licence.
