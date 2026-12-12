---
name: cost-table
description: Turn an exam's results file into a table of calls, cost, tokens per case and tokens per right answer, per arm. Use when deciding whether a costlier prompt or model earned its price.
---

# cost-table

`python -I -B scripts/costs.py RESULTS.jsonl`.

Parents: cost-per-right x exam results

Status: Tool: its selftest passes; its usefulness here is not yet measured.
