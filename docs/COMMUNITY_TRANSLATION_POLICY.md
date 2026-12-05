# Community translation policy

This document defines the operating model of the Translation-RenPy-Games project
for the production and distribution of French translations of Ren'Py games.

## Objective (non-commercial)

- We are a non-commercial community project.
- We produce free French translations of Ren'Py games.
- Our goal is to allow French-speaking players to enjoy games in their language.
- Translations are free of charge. We do not sell translations or games.
- We do not distribute modified APKs, original APKs, or original game assets.

## How Ren'Py translations work

- Ren'Py games store their dialogue and strings in `.rpy` script files.
- A translation consists of a set of French `.rpy`/`.rpt` translation files that
  override the original strings at runtime.
- Players install a translation by copying the French files into the `game/tl/french/`
  (or equivalent) directory of their own legitimate copy of the game.
- The translation files contain only translated text and the minimal Ren'Py
  boilerplate required; they do not contain game assets or the original scripts
  in distributable form.

## Installation of French files

- The end user must own a legitimate copy of the game.
- The user downloads the French translation files from our distribution channel.
- The user places the files in the appropriate `tl/french` folder of their game.
- No patching of the original APK is required or performed by us.

## Distinction between translation and original game

- The translation is a derivative work based on the game's text.
- The translation is not the game: it cannot be played on its own.
- The original game (code, assets, binaries) remains the property of its
  developer and is never redistributed by us.
- Our deliverable is exclusively the French translation files.

## Developer rights

- The developer retains all rights to their game, scripts, assets and trademarks.
- We request explicit written permission before any processing of proprietary
  scripts (see `docs/permission_requests/`).
- We identify our work as an unofficial fan translation and preserve credits and
  copyright notices.
- We follow any conditions or restrictions set by the developer (credit format,
  distribution limits, scope, etc.).
- A community invitation to translate is treated as an invitation to collaborate,
  never as blanket authorization for storage or redistribution.

## Conditions of publication

- Only French translation files whose distribution is explicitly authorized may
  be published.
- Publication happens only after written authorization covering the relevant
  operations (extraction, private storage, modification, AI-assisted translation,
  collaboration, retention, publication, player installation, official
  integration).
- Work files (original scripts) stay in a private, access-restricted repository
  and are never published.
- No game is declared AUTORISE without written proof covering the operations
  concerned.

## Takedown procedure

- Any rights holder may request removal of a published translation at any time.
- On request, we remove the translation files from our distribution channels
  and from the private repository within a reasonable timeframe.
- We acknowledge the request and confirm removal to the rights holder.
- Removal does not require justification; the rights holder's request is
  sufficient.
- We keep a record of takedown requests for traceability.

## Related documents

- `docs/permission_requests/TEMPLATE.md` — request template.
- `docs/permission_requests/CONTACT_TRACKER.md` — tracking of the 21 requests.
- `docs/AGENT_WORKFLOW.md` — agent responsibilities.
- `docs/PRIVATE_REPO_CREATION.md` — private companion repository setup.
