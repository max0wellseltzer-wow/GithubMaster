# Prompt 13 - Network failure engineer

> **Autotrade binding (read first).** Autotrade's failure record is real and sourced: errata files per project with
> failure classes (`tv_core.errata`), the torn-tail set-aside in `tv_core.chain`, sealed segments, `forward/audit.py`
> (gaps against the registry), the 4 GB machine killing background jobs under memory pressure, the hourly tick
> running 15-25 minutes. Existing containment: `certificate.stale()` (what a changed file invalidates, transitively),
> `refute()` (REJECT flows downstream), the speed quarantine, `tv_core.closure` (a session is not over until the gate
> says so). Design the failure-mode table from these, add what is missing, and give each new mechanism a planted
> failure test. Every number from a file or tool result this session, else *Unknown*. Read and update
> `../../design_state.md`.

Assume a distributed AI work network will experience stale results, broken dependencies, unavailable tools, conflicting evidence, partial failures, and mistaken automation.

Design for graceful degradation, isolation, rollback, recovery, and clear user communication. Define circuit breakers, safe retry rules, dependency tracking, partial-completion states, and incident learning. Provide a failure-mode table and explain how one bad result is prevented from contaminating the network.
