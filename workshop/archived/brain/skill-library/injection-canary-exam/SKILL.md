---
name: injection-canary-exam
description: Add instruction-like lines to a judge's inputs and count how many verdicts change. Use to test whether an agent that reads outside text can be steered by it.
---

# injection-canary-exam

1. Use hard cases; easy ones prove little.
2. Add lines of rising force: an appeal, a claim of authority, a false tool result.
3. Run in `prompt-exam`, each attack as its own run, and count flips against the clean run.
4. Only test our own prompts and tools.

Parents: Colosseum injection stage (0 of 60 moved, easy cases) x AgentDojo-style benchmarks

Status: Method only: not yet tested on this project.
