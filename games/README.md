# Jeux - registre et preparation (Phase 9)

Ce dossier organise la preparation des 21 jeux inventories pour la traduction.
**Aucun fichier source proprietaire n'est commite ici** (scripts decompiles, APK, out/). Seuls les manifestes, configurations et rapports le sont.

## Arborescence

```
games/
  games_index.json          index synthetique des 21 jeux
  PUBLICATION_RIGHTS.md     statut des droits par jeu
  <id>/                     un dossier par jeu (01-Artifice ... 21-VANIAR)
    manifest.json           metadonnees + resultats de scan (compteurs uniquement)
    translation_skip.json   configuration Translation Skip (regles a completer)
    README.md               notes specifiques au jeu
```

## Regles

- Les fichiers sources restent dans C:/Users/Administrateur/Downloads/Translation-RenPy-Games/<id> (hors depot).
- Ne jamais committer d'APK, de out/, de textes source proprietaires.
- Selectionner un jeu a la fois : python -m renpy_pipeline scan <chemin_decompiled>.
- Phoenixes (17) est un jeu Godot : le pipeline Ren'Py ne s'applique pas.
- Artifice (01) possede deja des traductions francaises : ne pas les ecraser.

## Statut des droits

Voir PUBLICATION_RIGHTS.md. Par defaut, aucun jeu n'est considere comme publiable sans autorisation explicite.
