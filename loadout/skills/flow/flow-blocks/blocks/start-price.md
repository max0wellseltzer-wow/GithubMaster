---
name: start-price
kind: check
does: Measure each arm's start context: first-request prompt tokens of a one-turn session, tool and skill counts.
in: last
out: startctx.jsonl
cost: 1
---
Run `python3 -B {{GHM}}/workshop/research/2026-12-17_start-layers/startctx.py <repo> ARM ...` (arms as presets or `PRESET:layer`), settings sources project,local.
Every turn re-reads the start: tokens x turns is the floor of a session. Record the table. Check claims against it:
2026-12-17 a deny list that missed Workflow saved nothing, the right list saved 57%.
