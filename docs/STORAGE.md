# Storage options for proprietary game files (Phase 10)

The public repository must never contain proprietary scripts or translations.
Only manifests, configurations and reports are versioned here. Game files live
elsewhere. Options compatible with the current GitHub architecture:

## Option A — Private companion repository (recommended)

- A separate **private** repository `Translation-RenPy-Games-Private` holds the
  decompiled games under the same `<id>/` layout.
- The public repository holds `games/<id>/manifest.json` referencing game ids.
- The translator agent clones the private repo with a deploy key / PAT stored in
  GitHub Secrets; the PC agent does the same.
- Pros: native Git workflow, history, branching, PRs, access control.
- Cons: requires a private repo and secret management; storage quota.

## Option B — Object storage with signed URLs

- Decompiled games uploaded to R2/S3 (or GitHub Releases marked private).
- Manifests store storage URIs + SHA-256; translator agent downloads via signed
  URLs with short expiry.
- Pros: no Git size limits, easy rotation.
- Cons: extra infra, URL expiry handling, audit complexity.

## Option C — Local staging (current)

- Files stay in `C:/Users/Administrateur/Downloads/Translation-RenPy-Games` on
  the operator machine. Manifests in the public repo point to local paths.
- Pros: zero infra, already in place.
- Cons: single machine, no remote agent access, no collaboration.

## Decision

Use **Option A** as the source of truth for any multi-agent or remote workflow,
keep **Option C** as the operator's working copy, and reserve **Option B** for
oversized assets. The public repository never receives proprietary content.