---
name: session-bill-last
description: Bill the newest finished session of a repo from its transcript, tokens by kind, the dollar cost, and the turn where the context grew most. Use when asked what the last session cost, how many tokens it used, or for a dollar figure on one session.
---

# Session bill (last)

Reads one session's transcript and sums its requests by token kind, with the price from the price table. It
reads only; nothing is written.

## Steps

1. Find the newest transcript of the repo. Claude Code keeps them under `~/.claude/projects/`, in a folder named
   after the repo's path with every character other than a letter or digit turned into `-`
   (for `/home/user/app` the folder is `-home-user-app`):
   ```bash
   T=$(ls -t ~/.claude/projects/<folder>/*.jsonl | head -1); echo "$T"
   ```
   Leave out the `subagents/` folder; the bill reads it on its own.
2. Bill it:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/limit/budget/budget.bill/bill.py "$T"
   ```
3. Read the lines the tool prints: the request totals (cache read, cache written, input, output), the helpers'
   totals, the dollars, the largest growth, and any cache break.
4. Give the figures with "about" and the price date printed in the table (`prices.json`). Prices change; the figure
   is as of that date.

## Report

```
SESSION:  <session id> (<date>), <requests> requests, <helpers> helpers
tokens:   read <n>, written <n>, input <n>, output <n>
dollars:  $<amount> (prices of <date>)
growth:   largest jump at request <n>, +<tokens>
cache:    broke at <request or never>
```

## Rules

- Dollars come from the table, never from a guess. Say which price date was used.
- A session with no transcript: say so. Do not estimate it from its length.
