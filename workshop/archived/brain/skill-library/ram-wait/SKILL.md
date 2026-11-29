---
name: ram-wait
description: Wait until free RAM is above a limit, then run a command, or give up at a deadline. Use on this 3.9 GB PC to start a job politely when others hold the memory.
---

# ram-wait

`python -I -B scripts/ramwait.py MIN_MB MAX_MINUTES -- COMMAND ARGS...`. It exits 3 if the deadline passes without running anything. It checks at the start only.

Parents: ram-gated-queue x token board's 700 MB limit

Status: Tool: its selftest passes; its usefulness here is not yet measured.
