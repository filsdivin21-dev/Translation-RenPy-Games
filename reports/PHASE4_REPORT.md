# Phase 4 — Traduction française complète du pilote `07-UnspokenWords`

**Date :** 2026-12-05
**Branche :** `feat/renpy-pipeline-phase4`
**Base :** `feat/renpy-pipeline-phase2` @ `bde22ba` (contient la Phase 1 `0c3d50c`)
**Périmètre :** un seul jeu (`07-UnspokenWords`). Aucun APK modifié, aucun
contenu de jeu commité, aucune PR fusionnée.

> **Correctifs apportés en Phase 5** (voir `reports/PHASE5_REPORT.md`). Le lint du
> vrai moteur (Ren'Py 8.5.1, la version réelle du jeu) a été obtenu et a invalidé
> deux points de ce rapport :
>
> 1. **492 blocs = 481 répliques + 11 menus est faux.** Le moteur ne crée aucun
>    identifiant pour ce jeu : ses menus se traduisent par des entrées `strings`,
>    pas par des blocs `translate <lang> <id>`. Les 11 blocs `episode1_*` étaient
>    orphelins. Corrigé (`nativegen` + `build_french.py`) : **481 blocs + 229
>    entrées `strings`**, aucun texte français modifié.
> 2. **Sept chaînes étaient définies dans deux fichiers** (`History`, `Save Game`,
>    `Load Game`, `Credits`, `Gallery`, `CLOSE`, `Settings`) : le moteur levait une
>    exception au démarrage. Corrigé par déduplication inter-fichiers.
>
> Après correction, le lint de l'arbre français est identique à celui de l'arbre
> sans français (0 erreur, 2 avertissements préexistants) et 481/481 identifiants
> sont confirmés par le catalogue généré par le moteur.

---

## 1. État des branches au démarrage (vérifié)

| Élément | Constat |
| --- | --- |
| Branche active | `feat/renpy-pipeline-phase2` |
| Commit Phase 2 | `bde22ba` — *feat: harden pipeline for direct translation (phase 2)* |
| Commit Phase 1 | `0c3d50c` — *feat: add standalone Ren'Py translation pipeline (phase 1)* |
| Arbre de travail | **non propre** : `reports/PHASE2_REPORT.md` (réécriture) et `tests/test_scan.py` (6 tests) étaient indexés mais non commités |
| Tests au démarrage | `134 passed, 2 skipped` |
| Phase 3 | **aucun commit, aucun rapport** : seuls les artefacts de travail existent dans le scratch (`units.json`, arborescence `game/`) |

**Constat important :** la Phase 3 (pilote) n'a laissé aucun commit, aucun
rapport et **aucun fichier de traduction du pilote de 50 unités**. Le pilote a
donc été reconstitué et rejoué en début de Phase 4 (voir §4).

---

## 2. Récupération des sources

* Scratch Phase 3 :
  `C:\Users\Administrateur\.pi-desktop\scratch\a8f12dbf-...\phase3_07_unspoken\`
* Contenu : `units.json` (906 unités) et `game/` (24 scripts `.rpy` + `tl/chinese`
  et `tl/vietnamese` d'origine).
* Reconstruction propre : `renpy_pipeline.xprefix.prepare_project` copie
  `game/` en retirant le préfixe `x-` de **chaque** composant de chemin
  (65 fichiers copiés, 0 composant sans préfixe).
* Le nouvel inventaire obtenu est **identique** à celui de la Phase 3 :
  24 fichiers, 906 unités, 0 problème, et la comparaison des multiensemble de
  textes source donne `only-in-phase3 = 0`, `only-in-phase4 = 0`.

Tous les artefacts de production restent dans `out/phase4_unspoken/`
(git-ignoré). Le dépôt ne contient que l'outillage et les rapports.

---

## 3. Inventaire réel et distinction texte / non-texte

Le scan de 906 unités contient des valeurs qui **ne sont pas du texte
traduisible** : propriétés de style lues comme des répliques
(`layout "gui/nvl.png"`, `style_prefix "help"`, `window_background`, `#000`,
`bottom_left`…). Les traduire casserait le jeu.

Filtrage appliqué (contexte de bloc : un `say` n'est du dialogue que dans un
`label`, jamais dans un `screen`/`style`/`init`) :

| Catégorie | Unités | Traduisibles |
| --- | --- | --- |
| `say` | 654 | 481 (dialogue réel dans `episode1`) |
| `menu` | 11 | 11 |
| `python_string` (`_()` / `_p()`) | 234 | 234 |
| `screen_string` | 7 | 7 |
| **Total** | **906** | **733** |
| Exclues (valeurs de style/écran non textuelles) | 173 | 0 |

Après déduplication : **667 textes distincts** (25 431 caractères).

---

## 4. Pilote de 50 unités

Les traductions du pilote de la Phase 3 n'étant pas conservées, le pilote a été
rejoué sur les 50 premières unités de l'inventaire de production :

* `validate.validate_pairs` sur 50 paires → **50 vérifiées, 0 erreur,
  6 avertissements** (textes identiques : noms propres, touches clavier,
  format `%d.%m %H:%M`).
* Rapport conservé : `out/phase4_unspoken/_work/validation_pilot50.json`.

Le lot a ensuite été intégré tel quel à la production (aucune retouche
spécifique au pilote).

---

## 5. Traduction

* Méthode : traduction **directe**, sans masquage (conforme à la Phase 2).
* Organisation : 9 lots de 75 textes distincts, contrôlés après fusion.
* Conservation stricte : balises `{i}`, `{b}`, `{a=…}`, interpolations
  `[mc_name]`, `[mc_lastname]`, `{w=…}`, `%%`, `\n` et spécificateurs de format
  (`{}`, `%d.%m %H:%M`).
* Terminologie suivie : `mc_name`/`mc_lastname` non traduits, prénoms
  conservés (Selene, Sofia, Zoey, Hana, Victor, Eileen), « Maman »/« Papa »
  pour les parents, tutoiement entre jeunes, vouvoiement de politesse pour
  Mme Wallins.
* Les valeurs non textuelles exclues du §3 ne reçoivent **aucune** entrée.

---

## 6. Génération des fichiers `tl/french/`

Deux mécanismes complémentaires, dans les mêmes fichiers :

1. **Blocs `translate french <identifiant>:`** (dialogue et choix de menu) via
   le nouveau module `renpy_pipeline/nativegen.py` ;
2. **Blocs `translate french strings:`** (`_()`, `_p()`, textes d'écran) via
   `generate.render_strings`.

### 6.1 Identifiants : algorithme du moteur, vérifié

`nativegen` reproduit `Restructurer.create_translate` /
`encode_say_string` de Ren'Py 8.5.3 (lus dans les sources du SDK local) :

```
md5( pour chaque réplique : code + "\r\n" )[:8]   avec   identifiant = <label>_<digest>
code = <who> + " " + encode_say_string(<texte>) [+ " with " + <transition>]
```

**Vérification indépendante :** le jeu embarque un catalogue chinois généré par
le moteur (`tl/chinese/script.rpy`, 481 identifiants). Les 481 identifiants
calculés pour le script courant sont **exactement** ces 481 identifiants :
`481 / 481`. Cela valide à la fois l'algorithme, le découpage (un bloc par
réplique sur cette version) et l'hypothèse que le script n'a pas changé depuis.

Les 11 identifiants de choix de menu ne peuvent pas être recoupés (le catalogue
chinois n'en contient aucun) ; ils suivent la même règle et sont signalés comme
**non vérifiés** au §10.

### 6.2 Fichiers produits (20 fichiers, 130 Ko)

| Fichier | Blocs `translate` | Entrées `strings` |
| --- | --- | --- |
| `script.rpy` | 492 (481 dialogue + 11 menus) | 47 |
| `screens.rpy` | 0 | 37 |
| `ui/screens/settings.rpy` | 0 | 26 |
| `ui/screens/extras.rpy` | 0 | 25 |
| `variables.rpy` | 0 | 15 |
| `ui/screens/game_menu.rpy` | 0 | 10 |
| `ui/screens/phone_stats.rpy` | 0 | 9 |
| `ui/screens/file_slots.rpy`, `phone_bio.rpy` | 0 | 8 chacun |
| `ui/screens/dialogue.rpy`, `phone_achievements.rpy` | 0 | 7 chacun |
| `ui/screens/main_menu.rpy` | 0 | 6 |
| `ui/screens/gallery.rpy`, `phone_home.rpy` | 0 | 5 chacun |
| `ui/screens/system.rpy` | 0 | 4 |
| `ui/screens/phone_gallery.rpy` | 0 | 3 |
| `ui/screens/phone.rpy` | 0 | 2 |
| `options.rpy`, `ui/screens/gallery_setup.rpy`, `phone_messages_list.rpy` | 0 | 1 chacun |
| **Total** | **492** | **227** |

Aucune entrée vide (`native.parse_file` : 719 unités, 0 `pending`).

---

## 7. Validation

| Contrôle | Résultat |
| --- | --- |
| `validate.validate_pairs` (667 paires) | **667 vérifiées, 0 erreur, 41 avertissements** |
| `validate.check_tl_directory(tl/french, sources=…)` | **719 vérifiées, 0 erreur, 76 avertissements** |
| `validate.check_language_configuration(projet)` | **0 erreur, 0 avertissement** |
| Unités vides dans l'arbre généré | **0** |
| Identifiants en double | **0** (492 blocs, 492 identifiants distincts) |
| `python -m pytest` | **141 passed, 2 skipped** |

Les 41 + 76 avertissements sont tous de code `IDENTICAL` : noms propres
(`Selene`, `Sofia`…), touches (`Ctrl`, `Tab`, `Shift+A`), chaînes de format
(`%d.%m %H:%M`) et `...`. Aucun n'est une erreur.

**Erreurs corrigées pendant la phase :** aucune erreur de validation n'a été
livrée ; les corrections ont porté sur l'outillage :

1. `nativegen.encode_say_string` : échappement des doubles espaces (règle
   `(?<= ) ` du moteur) — sans quoi les identifiants de répliques contenant
   deux espaces auraient été faux.
2. Prise en charge de la clause `with <transition>` dans le calcul
   d'identifiant : 2 répliques (`z "…" with hpunch`, `a "*Glares…*" with
   hpunch`) produisaient un identifiant erroné. Après correction : 481/481.
3. Découpage en blocs : l'hypothèse « lignes consécutives = un bloc » a été
   testée puis **abandonnée** au profit de « un bloc par réplique », seule
   hypothèse compatible avec les 481 identifiants du moteur.

---

## 8. Tests moteur (lint Ren'Py)

**Le lint moteur n'a pas pu être obtenu.** Preuves et diagnostic :

1. `renpy.exe` échoue immédiatement :
   `ModuleNotFoundError: No module named 'encodings'` — le SDK local n'a
   **pas** de bibliothèque standard Python (`lib/python3.12` ne contient que
   des paquets annexes, ni `os.py`, ni `encodings/`).
2. Ajout temporaire de la stdlib officielle (`python-3.12.10-embed-amd64`,
   `python312.zip` placé dans `lib/`) : l'interpréteur démarre alors
   (`Python 3.12.7`), mais le **code source du SDK est amputé** :
   * `bootstrap.py` contient `try: pass` à la place de l'import du module
     Ren'Py ;
   * `import_all()` n'importe pas `renpy.object` ni `renpy.revertable`
     (`AttributeError: module 'renpy' has no attribute 'object'`) ;
   * après ajout de ces imports, `renpy/display/core.py` échoue à son tour
     (`module 'renpy.display' has no attribute 'render'`).
3. Conclusion : cette copie du SDK n'est pas réparable par configuration ;
   il faut un **SDK officiel complet** (ou un conteneur Linux avec le SDK).
   `tests/test_sdk_lint.py` reste **ignoré**, comme en Phase 2.

Le SDK a été **remis dans son état d'origine** (md5 des deux fichiers modifiés
vérifiés à l'identique après restauration ; le `python312.zip` ajouté a été
supprimé). Aucune modification permanente n'a été laissée sur le poste.

**Aucune exécution du jeu n'a donc été effectuée** : le rendu en jeu (polices,
retour à la ligne, enchaînement des scènes) reste **non vérifié**.

> **Levée en Phase 5** : avec le SDK officiel **8.5.1** (la version réelle du jeu,
> `script_version.txt` = `(8, 5, 1)`), le lint moteur fonctionne et le jeu a été
> lancé pour de vrai (dialogues et interface en français constatés). Voir
> `reports/PHASE5_REPORT.md` §4 et §6.

---

## 9. Taux de couverture

| Mesure | Valeur |
| --- | --- |
| Unités issues du scan | **906** |
| Unités textuelles réelles | **733** |
| Unités traduites et écrites dans `tl/french` | **733 (100 %)** |
| Textes distincts à traduire | **667** |
| Textes distincts traduits | **667 (100 %)** |
| Entrées écrites dans `tl/french` | **719** (492 blocs + 227 `strings`) |
| Unités restantes | **0** |
| Valeurs non textuelles volontairement exclues | 173 (83 textes distincts) |

---

## 10. Limites explicites

1. **Lint moteur non exécuté** (voir §8) : la conformité syntaxique repose sur
   `validate.py` + `native.py`, pas sur le parseur du moteur.
2. **Aucune partie jouée** : ni sur poste (SDK inutilisable), ni sur Android.
3. **Identifiants de menu non recoupés** (11 blocs `episode1_*`) : la règle
   appliquée est celle du moteur, mais le catalogue chinois ne contient aucun
   bloc de menu pour la vérifier. Si le moteur attend un autre schéma, ces
   11 choix resteront en anglais — sans casser le jeu.
4. **Chaînes communes du moteur** (`renpy/common`, 626 entrées dans
   `tl/chinese/common.rpy`) non traduites : hors des 906 unités demandées.
   Les menus « Êtes-vous sûr de vouloir quitter ? » resteront en anglais.
5. **Choix de police** : le catalogue chinois force `NotoSansSC` via des blocs
   `translate chinese style/python`. Aucun équivalent n'est écrit pour le
   français (police par défaut du jeu), donc aucun risque de police manquante.
6. **Droits** : la traduction reste un contenu dérivé d'une œuvre
   propriétaire. Rien n'est publié, distribué ni commité ; toute diffusion
   reste soumise à l'accord de l'auteur.

---

## 11. Verdict

**GO pour la Phase 5**, avec deux réserves à traiter en parallèle :

* la couverture est **complète et validée statiquement** (0 erreur sur
  667 paires et sur 719 entrées générées, 481/481 identifiants recoupés avec
  le moteur) ;
* mais **aucune preuve d'exécution** n'existe encore : le lint et une partie
  réelle restent à faire sur un SDK officiel ou un appareil.

Recommandation pour la Phase 5 : réutiliser telle quelle la chaîne
`scan → traduire → validate → native-build + generate → check`, et bloquer la
publication de toute traduction tant que le lint moteur et une partie jouée
n'ont pas été obtenus.
