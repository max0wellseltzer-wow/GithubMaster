---
name: session-bill-turns
description: Bill one session request by request, to find which turn grew the context, which turn broke the prompt cache, and what each turn cost in tokens. Use when a session's cost jumped, when cache misses are suspected, or when asked which turn was expensive.
---

# Session bill (turns)

The same bill as `session-bill-last`, with one line per request. Use it to find the turn to blame, not just the
total.

## Steps

1. Choose the transcript: the newest one of the repo, or one named by the owner.
   ```bash
   T=$(ls -t ~/.claude/projects/<folder>/*.jsonl | head -1)
   ```
   (`<folder>` is the repo's path with every other character than a letter or digit turned into `-`.)
2. Bill it request by request:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/limit/budget/budget.bill/bill.py "$T" --turns
   ```
3. Read the one-line-per-request table and note:
   - the request where the context grew most (the tool prints it);
   - every request where the cache broke (a request that wrote the cache again instead of reading it);
   - the requests after a long pause, which are the likely cache breaks.
4. For the expensive turn, look at what the transcript shows it did: the tool results it read, or a hook's output
   (the bill lists the hook outputs by size).

## Report

```
TURNS:   <requests> requests, $<amount> (prices of <date>), about
biggest: request <n>: +<tokens> context, $<amount>
breaks:  request <n> (after a pause of <minutes>), or none
cause:   <what that turn read or printed>
```

## Rules

- Quote the request numbers the tool printed. Do not renumber them.
- A cache break is a fact in the table. The cause is a guess until the transcript shows it; say which.
