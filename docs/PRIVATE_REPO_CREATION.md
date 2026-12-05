# Creating the private companion repository

The `gh` CLI and GitHub tokens are unavailable in this environment, so the
repository must be created through the GitHub web interface.

## Steps (manual, by the repository owner)

1. On GitHub, create a new repository named `Translation-RenPy-Games-Private`.
2. Set visibility to **Private**.
3. Do not initialize with a README (we will push the template).
4. Clone it locally:
   `git clone https://github.com/<owner>/Translation-RenPy-Games-Private.git`
5. Copy the contents of `private_repo_template/` from the public repository into
   the clone.
6. Commit and push:
   ```
   git add -A
   git commit -m "chore: initial private companion repo structure"
   git push origin main
   ```
7. Add collaborators (translator agent account) with **Write** access only.

## Verification

- Repository is private (visibility check on GitHub).
- No APKs, no secrets, no `.env` files present.
- `manifests/` contains SHA-256 for every file (initially empty).
- Branch protection: `main` requires PR review (no direct push).

## State

As of Phase 11, the template exists locally under `private_repo_template/` in
the public repository. The actual private repository has NOT been created yet
(no GitHub token available). The owner must perform the steps above.