#!/usr/bin/env python3
"""Sanitized example: local semantic search over the memory corpus.

Embeddings via a LOCAL Ollama model (nothing leaves the machine); vectors in an
embedded LanceDB table. This is a trimmed illustration of the real entrypoint —
error handling and the incremental indexer are omitted for clarity.

    python search.py "what did I decide about hosting"
    python search.py -n 10 --json "portfolio rebalance"
"""
import argparse
import json
import sys

import lancedb
import ollama

DB_PATH = ".semantic/lancedb"
TABLE = "memory"
EMBED_MODEL = "nomic-embed-text"  # local, via Ollama


def embed(text: str) -> list[float]:
    """Embed a query locally. No network egress beyond localhost Ollama."""
    return ollama.embeddings(model=EMBED_MODEL, prompt=text)["embedding"]


def search(query: str, n: int) -> list[dict]:
    db = lancedb.connect(DB_PATH)
    table = db.open_table(TABLE)
    hits = table.search(embed(query)).limit(n).to_list()
    return [
        {
            "score": round(1 - h["_distance"], 3),  # cosine distance -> similarity
            "file": h["file"],
            "heading": h.get("heading", ""),
            "snippet": h["text"][:200],
        }
        for h in hits
    ]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="+")
    ap.add_argument("-n", type=int, default=6)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    results = search(" ".join(args.query), args.n)

    if args.json:
        print(json.dumps(results, ensure_ascii=False))
    else:
        for i, r in enumerate(results, 1):
            print(f"[{i}] {r['file']} > {r['heading']}  (score {r['score']})")
            print(f"    {r['snippet']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
