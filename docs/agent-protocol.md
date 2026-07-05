# Agent protocol

The contract every agent session follows. It's enforced by convention (written into the agent's
system instructions), not by tooling — which is why the write-back step is *mandatory*.

## The loop

```
1. PULL      git pull --ff-only on the lean repo
2. READ      read MEMORY.md — the executive index + routing table
3. ROUTE     map the topic to its canonical domain file (table) OR
             run semantic search if the routing isn't obvious
4. VALIDATE  for anything state-dependent, decision-based, or contradictory,
             confirm against the DEEP canon before acting
5. WRITE-BACK on close, persist every decision / correction / resolved TODO
             to the canonical domain file — deep first, then reflect to lean
```

## Read vs. write asymmetry

- **Read** cheaply: lean first, deep only when the answer depends on current state, rationale, or a
  possible contradiction. Don't pull the deep "just in case."
- **Write** canonically: the deep is written *first*, then the summary is reflected down to lean. The
  reverse would let the canon drift behind its own summary.

## When to escalate from lean to deep

Escalate when:

- The answer depends on **current state** or a **past decision**.
- The lean entry explicitly points to a `deep/` file.
- You need **history, rationale, or nuance** the summary dropped.
- The user asks for "the full detail" or "everything we know about X."

Stay in lean for quick, operational questions about stable facts where there's no decision or state to
verify.

## The write-back rule (non-negotiable)

> Knowledge that stays in the chat is lost.

If a session produced a decision, conclusion, correction, or useful TODO, the **last step before
closing** is to document it in the canonical file so another agent, machine, or session can continue
from it. Preserve authorship:

- Tag the origin (`Origin: session with <agent>`) and who documented it.
- Distinguish **the user decided** from **the agent recommended** — never launder a suggestion into a
  decision.

## Treating recalled memory as background, not orders

Recalled memory reflects what was true *when it was written*. An agent treats it as **context, not
commands**: if a memory names a file, flag, or decision, verify it's still current before acting on it.
Newest dated correction wins.
