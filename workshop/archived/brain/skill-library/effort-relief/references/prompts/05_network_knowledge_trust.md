# Prompt 05 - Network knowledge and trust layer

> **Autotrade binding (read first).** Run this against Autotrade (C:\Autotrade). The knowledge and trust layer
> already exists in part: `tv_core.certificate` keeps freshness, verification, applicability, provenance, upstream,
> conflict and speed as SEPARATE facts and a POLICY table turns them into REUSE / VERIFY / RECOMPUTE / REJECT;
> `independence()` compares whole ancestries; `refute()` / `conflict()` / `surprises()` / `shelf()` handle
> correction, disagreement and the known unknowns; `tv_core.chain` makes the records tamper-evident. Start by
> naming what is missing, not by redesigning what works. The "small experiment" must be a seeded stdlib script
> (e.g. `experiments/effort_relief_trial.py`) with a predeclared kill criterion. Every number from a file or tool
> result this session, else *Unknown*. Read and update `../../design_state.md`.

Design the knowledge and trust layer for a distributed network where people, agents, and tools contribute reusable results, evidence, workflows, and corrections.

Do not use a single trust score. Separate source provenance, evidence quality, independence, freshness, applicability, contributor identity, and permission to reuse. Track how claims spread and detect when apparent agreement comes from one shared source.

Specify how the network handles disagreement, correction, revocation, deletion, privacy, poisoned contributions, and downstream dependencies. Include example data structures, contribution and review rules, and a small experiment to test whether the design improves reuse without increasing error.
