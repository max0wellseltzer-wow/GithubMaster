---
name: start-text-weigh
description: Weigh the text files that load into sessions in bytes and rough tokens, largest first, with their longest lines. Use when looking for start-up token cuts.
---

# start-text-weigh

`python -I -B scripts/weigh.py FILE...`. Tokens are bytes divided by 4, a rough guess: measure billed tokens for a real answer.

Parents: Token board x memory-tiers-map

Status: Tool: its selftest passes; its usefulness here is not yet measured.
