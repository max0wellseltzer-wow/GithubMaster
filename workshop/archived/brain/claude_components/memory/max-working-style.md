---
name: max-working-style
description: "How Max works with Claude — verification culture, mid-turn directive streams, multi-session coordination"
metadata:
  node_type: memory
  type: user
  originSessionId: 085faced-8dfd-45cc-835a-204df9b7a37a
  modified: 2026-10-06T05:13:08.582Z
---

Max (Maxwell Seltzer) runs long autonomous builds with strict verification culture: every claim needs its evidence, expected results written before runs, append-only records, self-reports never trusted (his order 87 / Autotrade D13 — verify another agent's claims from the records). He often runs multiple Claude sessions at once (Claude Code + background "Autotrade" session + Claude Desktop); coordinate via the writer-pen chain and ListAgents/notify_when_idle, and expect his restore/fix work to land mid-session. He sends rapid mid-turn directive streams (epistemics probes like "what don't you know", scope adds, "brainstorm creatively") — fold them into the running mandate in order, answer the probes honestly in the final report, and do not let them derail a committed step.

**Why:** his systems (Autotrade CLAUDE.md, SLOPOG orders 11/50) encode exactly this: ask echo, literal reading plus named fork, scope freeze, finish the current step.
**How to apply:** READBACK before acting; queue new asks; per his order 96, qualify every "clean" verdict with its coverage; end long sessions with a copy-pastable continuation block.
