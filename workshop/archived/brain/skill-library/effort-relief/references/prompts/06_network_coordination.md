# Prompt 06 - Network coordination

> **Autotrade binding (read first).** Run this against Autotrade (C:\Autotrade). The coordinated parties are Max,
> Claude sessions (one writer at a time - the pen, D44; clones landed with `tv_core.land`), subagents and forks,
> the cloud branch, and the hourly tick (which owns :00-:20 on a 4 GB machine - schedule around it). The task
> graph already partly exists as `tv_core.wire` / `wiremap` (edges and loops) and `certificate.depends_on`.
> "Ask a person" means Max's task file (`maxwellsPersonalnotes/YOUR_TASKS_*.md`) and only for his facts, money or
> rules (D69). "Refuse" includes D22 (no real orders) and D1 (no TradingView automation). Accepted outcome =
> survives the pre-registered gate and later forward evidence. Every number from a file or tool result this
> session, else *Unknown*. Read and update `../../design_state.md`.

Design a network that coordinates tasks among humans, AI agents, tools, and teams while minimizing handoffs, waiting, duplicated effort, and unnecessary automation.

Model tasks as a dependency graph. For each task, decide whether to reuse, delegate, recompute, verify, ask a person, wait, stop, or refuse. Account for capability, cost, latency, workload, permissions, risk, and reversibility.

Explain task discovery, routing, ownership, conflict resolution, interruption recovery, partial completion, and safe retries. Show how the network avoids agent echo chambers, overload, hidden human labor, and cascading failures.

Give a concrete end-to-end example, an architecture diagram, measurable success criteria, and a staged implementation plan.
