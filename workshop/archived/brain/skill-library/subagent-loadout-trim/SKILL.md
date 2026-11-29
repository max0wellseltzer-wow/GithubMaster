---
name: subagent-loadout-trim
description: Trims what a subagent receives to its job and prices the saving. Use this whenever a spawned worker gets the full session context without needing it.
---

# subagent-loadout-trim

1. Read .claude/agents/lean-worker.md and the preamble the session adds to it.
2. List each line and mark NEEDED, USEFUL or DEAD for the stated task.
3. Count characters before and after with `wc -c` and divide by four for tokens.
4. Report the trimmed block. A trimmed block is a hypothesis until a run matches the full one.

Parents: subagent-preamble (one standard block for workers) x clutter-price (price the trimmed lines) x LOADOUT

Status: Method only: not yet tested on this project.
