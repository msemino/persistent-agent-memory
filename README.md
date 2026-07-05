# Persistent Agent Memory

**A two-tier persistent memory system for AI coding agents — portable summary + canonical source of truth, kept in sync automatically, searchable by meaning.**

> Case study. This repository documents the *architecture* of a real, running system.
> All examples use invented data. No private content is included.

---

## The problem

AI coding agents (Claude Code, Codex, and friends) are stateless across sessions. Every new
conversation starts cold: the model re-derives who you are, what you're working on, and what was
already decided. That produces three recurring failures:

1. **Amnesia.** Decisions made yesterday are re-litigated today.
2. **Context-window cost.** Dumping *everything* the agent might need into the prompt is slow and
   expensive — and most of it is irrelevant to the task at hand.
3. **Drift.** When memory lives in one giant file, it rots. Nobody prunes it, contradictions pile
   up, and the agent can't tell which version is current.

The naive fix — "one big `MEMORY.md`" — solves amnesia but makes cost and drift worse. This project
is the design that came out of living with that pain: **separate what the agent loads on every turn
from what it consults on demand, and make the two provably consistent.**

---

## The design in one sentence

Two layers — a **lean** portable summary loaded into context every session, and a **deep** canonical
store consulted on demand — bound by the invariant **`deep ⊇ lean`**, kept in sync by git hooks and a
nightly job, and made retrievable by a **local semantic-search** layer for when manual routing fails.

---

## Architecture

```mermaid
flowchart TB
    subgraph AGENT["AI agent session (stateless)"]
        A1["1. pull lean repo"]
        A2["2. read MEMORY.md<br/>(index + routing rules)"]
        A3["3. route to canonical domain file"]
        A4["4. validate current state against DEEP"]
        A5["5. on close: write-back<br/>decision / correction / TODO"]
        A1 --> A2 --> A3 --> A4 --> A5
    end

    subgraph LEAN["LEAN layer — portable, fast to load"]
        L1["MEMORY.md — executive index + routing table"]
        L2["domains/*.md — per-domain summaries"]
        L3[".semantic/ — local vector index"]
    end

    subgraph DEEP["DEEP layer — canonical source of truth"]
        D1["full history, rationale, nuance"]
        D2["_lean-mirror/ — full copy of LEAN"]
        D3["Docsify wiki — served 24/7 (Docker/nginx)"]
    end

    subgraph GH["GitHub (durable backup + distribution)"]
        G1["private repo: lean"]
        G2["private repo: deep"]
    end

    A2 -.reads.-> L1
    A3 -.reads.-> L2
    A4 -.reads on demand.-> D1
    A5 -.writes first.-> D1

    L1 -- "git push (hook)" --> G1
    D1 -- "git push (post-commit hook)" --> G2
    G1 -- "nightly cron: fetch + rsync --delete" --> D2
    D1 --> D3
```

### The two layers

| | **Lean** | **Deep (canonical)** |
|---|---|---|
| Role | Portable summary loaded every session | Source of truth: full history, rationale, nuance |
| Optimized for | Low context-window cost, fast routing | Completeness, auditability |
| Lives on | Laptop + GitHub | Home server + GitHub + `_lean-mirror/` inside deep |
| Written | Derived / summarized *from* the deep | First — every decision lands here before anywhere else |
| Read | Every turn | On demand (state checks, contradictions, "give me the full detail") |

The **invariant** that makes this safe: **`deep ⊇ lean`**. Everything in the lean summary also exists
in the canonical store. A nightly job re-mirrors the lean repo into `deep/_lean-mirror/`, so the
canon can never silently fall behind its own summary.

### The source-of-truth rule

> **If it didn't reach `origin/main`, it isn't saved.**

Chat output is ephemeral. A decision that lives only in a conversation is lost the moment the window
closes. So the **last mandatory step of any useful session** is to write the decision/correction/TODO
into the canonical domain file, commit, and push. Conflicts are resolved by **the newest dated
correction wins** — every entry is dated (`YYYY-MM-DD`, always absolute, never "yesterday").

---

## Retrieval: semantic search over manual routing

Manual routing (a table of "if the topic is X, open file Y") is fast but brittle — it fails on
queries that don't map cleanly to a known domain. So the lean repo carries a **local semantic index**:

- **Embeddings:** [Ollama](https://ollama.com) running `nomic-embed-text` — *local*, no data leaves the
  machine.
- **Vector store:** [LanceDB](https://lancedb.com) — embedded, no server to run.
- **Unified search:** one command queries the lean *and* deep indexes and merges by score, so you get
  the best hit regardless of which layer it lives in.
- **Re-indexing:** automatic via a `post-commit` git hook; manual re-index available for full rebuilds.

**Routing rule for the agent:** on a *pointed* question where the routing table isn't obvious, run
semantic search *before* answering from memory. For broad "where do things stand" questions, fall back
to the executive index.

Why local embeddings matter here: the corpus is personal. Sending it to a hosted embedding API would
leak exactly the content this system is designed to protect. Local-first isn't a preference — it's the
threat model.

---

## Sync: how consistency stays automatic

The whole thing falls apart if keeping the layers in sync is manual work. It isn't:

- **Deep auto-push.** A `post-commit` hook on the canonical repo pushes every commit to GitHub
  immediately. You can't forget to back up.
- **Lean → deep mirror.** A nightly cron job on the server runs `git fetch` + `reset --hard origin/main`
  on a read-only clone of the lean repo, replicates it with `rsync --delete` into `deep/_lean-mirror/`,
  then commits and pushes the deep. This *enforces* the `deep ⊇ lean` invariant instead of trusting a
  human to maintain it.
- **Force-sync escape hatch.** The same script runs on demand when you don't want to wait for the cron.
- **Live wiki.** The deep store is published as a [Docsify](https://docsify.js.org) wiki served 24/7
  from a Docker/nginx container (`--restart unless-stopped`, vendored assets so it works offline).
  Committing a markdown file updates the human-readable wiki with no build step.

See [`docs/sync.md`](docs/sync.md) for the hook and cron details.

---

## Design decisions & trade-offs

| Decision | Why | Trade-off accepted |
|---|---|---|
| **Two tiers instead of one file** | Context-window cost vs. completeness are in tension; splitting lets each side optimize independently | More moving parts; needs the `deep ⊇ lean` invariant to stay honest |
| **Deep is canonical, lean is derived** | A single source of truth prevents "which copy is right?" | Lean can lag intra-day until the next mirror; acceptable for a summary |
| **Markdown + git, not a database** | Human-readable, diffable, greppable, zero infra to read; survives tooling changes | No rich queries without the semantic layer bolted on |
| **Local embeddings (Ollama)** | The corpus is private by definition | Requires a machine with a running Ollama; slower than a hosted API |
| **Newest dated correction wins** | Deterministic conflict resolution an agent can apply mechanically | Requires discipline: every entry must be dated |
| **Write-back is the *last* step, mandatory** | Knowledge that stays in chat is lost | Adds a step to every session; enforced by protocol, not tooling |
| **Docsify over a static-site generator** | Reads markdown live, no build; offline via vendored assets | Less pretty than a full SSG |

---

## What's in this repo

```
persistent-agent-memory/
├── README.md                     ← this case study
├── docs/
│   ├── architecture.md           ← deeper dive on the two-tier model
│   ├── sync.md                   ← hooks, cron, mirror mechanics
│   └── agent-protocol.md         ← the read/route/validate/write-back loop
├── examples/
│   ├── MEMORY.md                 ← sanitized example of the lean index
│   ├── domains/inversiones.md    ← sanitized example of a domain summary
│   ├── .semantic/                ← sanitized semantic-search entrypoint
│   └── hooks/post-commit         ← the auto-push + re-index hook
└── LICENSE
```

Everything under `examples/` uses **invented data** for a fictional persona. The real memory store is
private.

---

## Stack

`Git` · `Markdown` · `Ollama (nomic-embed-text)` · `LanceDB` · `Python` · `PowerShell` · `Docker` ·
`nginx` · `Docsify` · `cron` · `rsync` · SSH · designed against Claude Code & Codex agent workflows.

---

## Status & provenance

Running in production as the personal memory backbone for a multi-agent workflow since 2026. This
repository is a sanitized architectural write-up, not the live store.

## License

[MIT](LICENSE)
