# `.semantic/` — local meaning-based retrieval

Recovers memory by *meaning*, not exact keyword — useful when you don't know which file to open.

## Why local

The corpus is personal. Embeddings run on a **local Ollama** model (`nomic-embed-text`), so no memory
content is ever sent to a hosted API. Local-first here is the threat model, not a preference.

## Stack

- **Ollama** (`nomic-embed-text`) — embeddings, local.
- **LanceDB** — embedded vector store, no server.

## Setup (fresh machine)

```sh
python -m venv .semantic/venv
.semantic/venv/bin/pip install lancedb ollama
ollama pull nomic-embed-text        # requires Ollama running
python .semantic/index.py --full    # build the index
```

## Use

```sh
python .semantic/search.py "what did I decide about hosting"
python .semantic/search.py -n 10 --json "portfolio rebalance"
```

## Re-indexing

Automatic via the `post-commit` hook (see [`../hooks/post-commit`](../hooks/post-commit)). The commit
that saves a fact also refreshes the index, so search is never stale. Manual full rebuild:
`python .semantic/index.py --full`.

> The unified search in the real system queries both the lean and deep indexes and merges by score.
> This example shows a single-index query for clarity.
