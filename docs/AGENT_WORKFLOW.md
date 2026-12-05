# Agent workflow — PC agent / Translator agent

## Agent PC (extraction, verification, integration)

Responsibilities:
1. Extract and prepare files from the original APK (local only, never published).
2. Verify SHA-256 of every extracted file against the public manifest.
3. Deposit ONLY files whose rights status is `AUTORISE` into the private
   companion repository, on a dedicated branch per game/batch.
4. Retrieve completed translations from the private repository.
5. Verify and integrate results into the games (check, native-build, no TS
   markers).
6. Update manifests and SHA-256 inventories.

Must not: translate, modify source text, publish proprietary content, or merge
PRs automatically.

## Agent Translator (translation)

Responsibilities:
1. Retrieve authorized files from the private companion repository.
2. Use the public pipeline (`Translation-RenPy-Games`) on those files.
3. Apply Translation Skip (skip-check / skip-resolve) before any translation.
4. Translate by batches, validate (validate, check), no TS markers in output.
5. Deposit translations on dedicated branches of the private repository.
6. Report progress via validation reports.

Must not: extract from APKs, modify originals, or publish.

## Hand-off contract

- PC -> Translator: branch `import/<game-id>/<batch>` in the private repo,
  containing authorized `.rpy` sources + config + skip inventory.
- Translator -> PC: branch `translation/<game-id>/<batch>` in the private repo,
  containing `tl/french/...` outputs + validation report.
- Neither agent mixes responsibilities; integration is always performed by the
  PC agent after verification.