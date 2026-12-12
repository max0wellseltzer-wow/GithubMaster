---
name: tool-output-bill
description: Add up how much text each tool returned across recent session transcripts, as rough tokens, and show totals only. Use to find which tool's output costs most.
---

# tool-output-bill

`python -I -B scripts/bill.py [DAYS=7] [PROJECTS_DIR]`. Rough: characters divided by 4. It prints no transcript text, and its output is safe to commit.

Parents: Token board's Tool output line x transcript-miner

Status: Tool: its selftest passes; its usefulness here is not yet measured.
