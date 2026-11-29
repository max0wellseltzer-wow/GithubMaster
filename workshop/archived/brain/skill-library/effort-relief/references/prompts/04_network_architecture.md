# Prompt 04 - Network architecture

> **Autotrade binding (read first).** Run this against Autotrade (C:\Autotrade). Its real "nodes" today are: Max;
> Claude Code sessions on one 4 GB PC (one writer at a time, D44, via `tv_core.writer`); a cloud Claude branch on
> GitHub (issue #33 tracks decision renumbering); the hourly forward tick (`tv-forward`); TradingView/Kraken
> exports as data sources (D1: no TradingView automation); GitHub as anchor witness (`tv_core.anchor`). The
> shared result is a certificate (`tv_core.certificate`). Accepted outcome = survives the pre-registered gate and
> later forward evidence. Every number from a file or tool result this session, else *Unknown*. The comparison of
> topologies must include "no network: one PC + git" as a real candidate. Read and update `../../design_state.md`.

Design a customizable AI Effort-Relief Network that connects people, AI agents, software tools, and organizations to reduce duplicated work and reach accepted outcomes with less total effort.

Treat it as a network of independently useful nodes—not one giant assistant. Specify node types, connections, protocols, identity, permissions, discovery, data flow, failure isolation, and how work can move between personal, team, and public networks.

For every shared result, preserve provenance, assumptions, verification, limitations, and conditions for reuse. Explain how the network prevents stale or unsupported claims from spreading.

Provide an architecture diagram, core data model, key protocols, threat model, and smallest viable prototype. Compare centralized, federated, peer-to-peer, and hybrid designs. Recommend one and explain what evidence could change your choice.
