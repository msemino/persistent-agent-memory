# Sync mechanics

The system stays consistent without manual effort. Three moving parts.

## 1. Deep auto-push (`post-commit` hook)

Every commit on the canonical repo is pushed to its private GitHub backup immediately. You cannot
forget to back up the source of truth.

```sh
# deep/.git/hooks/post-commit
#!/bin/sh
git push origin main
```

Push auth uses a dedicated deploy key so it works headless on the server (no interactive credentials).

## 2. Lean → deep mirror (nightly cron)

A scheduled job enforces the `deep ⊇ lean` invariant:

```sh
# runs nightly on the server
cd "$LEAN_CLONE"                       # read-only clone of the lean repo
git fetch origin && git reset --hard origin/main

rsync -a --delete "$LEAN_CLONE"/ "$DEEP"/_lean-mirror/ \
      --exclude '.git'

cd "$DEEP"
git add -A
git commit -m "sync: refresh _lean-mirror from lean" || true   # no-op if nothing changed
git push origin main
```

Key properties:

- **Idempotent.** If the lean hasn't changed, the commit is a no-op (`|| true`).
- **`--delete`** means the mirror is a *true* copy — deletions in lean propagate, so the mirror can't
  accumulate stale files.
- **Read-only clone + `reset --hard`** means local drift on the server never corrupts the mirror.

An on-demand version of the same script exists as an escape hatch when you don't want to wait for the
cron.

## 3. Live wiki (Docsify)

The deep store is published as a browsable wiki:

- **Docsify** reads the markdown files live — no build step. Commit a file, the wiki updates.
- Served by **nginx in Docker**, `--restart unless-stopped`, so it survives reboots.
- **Assets vendored** (no CDN dependency) so it works with no internet.

## Semantic re-index (`post-commit`)

The same commit that saves a fact also refreshes the vector index, so semantic search is never stale:

```sh
# lean/.git/hooks/post-commit (excerpt)
python .semantic/index.py --incremental
```

See [`examples/hooks/post-commit`](../examples/hooks/post-commit) for the combined hook.
