---
name: turn-cost-by-tag
description: Adds token cost to each tagged turn and shows what META turns cost in total. Use this whenever Max asks what the process work cost.
---

# turn-cost-by-tag

1. Take the tagged log and the transcript token counts per turn.
2. Sum tokens for OBJECT, META and MIXED turns.
3. Show each sum as a share of the total.
4. Say which counts were measured and which were estimated.

Parents: token-usage-guide (price from the table) x hook-cost-ledger (cost read from real transcripts) x DRIFT

Status: Method only: not yet tested on this project.
