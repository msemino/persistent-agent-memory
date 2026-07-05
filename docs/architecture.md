# Architecture — the two-tier model

## Why two tiers

The core tension in agent memory is **cost vs. completeness**:

- Load everything on every turn → the agent has full context but the prompt is huge, slow, and
  expensive, and most of it is noise for the current task.
- Load nothing → cheap prompts, but the agent is amnesiac and re-derives context every session.

A single file forces you to pick a point on that spectrum and live with it. Two tiers let you have
both: a small, always-loaded **lean** summary for orientation and routing, and a large, on-demand
**deep** store for the actual detail.

## Lean layer

- **`MEMORY.md`** — the executive index. Loaded into context every session. Contains:
  - A *snapshot* of current state (where things stand right now).
  - A **routing table**: "topic X → open canonical file Y."
  - The protocol rules (pull, read, validate, write-back).
- **`domains/*.md`** — one summary file per life/work domain. Read when the routing table points there.
- **`.semantic/`** — the local vector index for meaning-based retrieval.

The lean layer is **derived**: it's a summary of the canon, never the origin of a fact.

## Deep layer (canonical)

- Full history, the *rationale* behind each decision, nuance the summary drops.
- **`_lean-mirror/`** — a complete mirror of the lean repo, refreshed nightly. This is what makes
  `deep ⊇ lean` a guarantee rather than a hope.
- Published as a live wiki for human browsing.

The deep layer is the **source of truth**. Every fact originates here.

## The `deep ⊇ lean` invariant

Everything in the lean summary must also exist in the deep canon. Enforced mechanically:

1. The lean repo is pushed to GitHub (its own hook).
2. A nightly job pulls the lean repo and `rsync --delete`s it into `deep/_lean-mirror/`.
3. That mirror is committed into the deep repo and pushed.

Because the mirror is a hard copy refreshed on a schedule, the canon can never silently fall behind
its own summary. If the lean says something, the deep contains it.

## Conflict resolution

When two entries disagree, **the newest dated correction wins**. This requires that:

- Every entry carries an absolute date (`YYYY-MM-DD`), never a relative one ("last week").
- Amounts always carry a currency.
- Corrections are additive (a new dated entry), not silent edits to old ones.

This gives an agent a deterministic, mechanical rule for resolving contradictions without human
judgment in the loop.

## Reading path vs. writing path

They are deliberately asymmetric:

- **Read:** lean first (cheap), deep on demand (when state, rationale, or a contradiction is at stake).
- **Write:** deep first (canonical), then reflect the summary down into lean.

Writing to the summary first would violate the source-of-truth rule and let the canon drift behind.
