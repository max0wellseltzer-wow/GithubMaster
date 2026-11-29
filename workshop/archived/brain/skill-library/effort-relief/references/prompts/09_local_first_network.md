# Prompt 09 - Local-first network

> **Autotrade binding (read first).** Autotrade IS local-first already: everything lives on one PC under
> C:\Autotrade, GitHub holds the repos and witnesses the anchors (`tv_core.anchor witness`), `tv_core.backup` copies
> to an external drive (currently blocked: the E: drive reports "No medium found" - Observed 2026-10-10). Private
> folders (`maxwellsPersonalnotes/`) are gitignored. API keys live only in user environment variables, never in
> files, chats or GitHub. Design from that reality: what must never leave the PC, what may go to GitHub, what the
> cloud branch may see. Every number from a file or tool result this session, else *Unknown*. Read and update
> `../../design_state.md`.

Design a local-first version of an AI Effort-Relief Network. Personal data and memory should remain under user control by default, while users can selectively share useful workflows or results.

Explain synchronization, conflict resolution, backups, deletion, offline operation, device loss, encryption, and sharing permissions. Identify what should never leave the user's device without explicit consent. Compare this design with a centralized service and state its limitations.
