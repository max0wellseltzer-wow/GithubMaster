---
name: cache-cost-advisor-pause
description: "Prices a long pause or model switch: dollars to re-cache the context, at 5-minute and 1-hour rates. Use when the owner plans a break or switch and asks 'what does coming back cost'. Reads only."
---

# Cache cost advisor (pause)

When a pause runs past the cache's life, the next request writes the whole context into the cache again, at the
write price, not the read price. This prices that return from the session's own last request. It writes nothing.

## Steps

1. Pick the session's transcript (the newest of the repo, or the one the owner names).
2. Read its context size and model in one step. The context is the last request's input, cache read plus cache
   written plus fresh input:
   ```bash
   python3 -S -B -c "
   import json, sys
   from pathlib import Path
   sys.path.insert(0, '{{GHM}}/loadout/kits/limit/budget/budget.fresh')
   import fresh_start as f
   ctx = f.contexts(Path(sys.argv[1]))
   print('last context tokens:', ctx[-1] if ctx else 0)
   " "<transcript>"
   ```
   Find the model of the session in the transcript (the `model` field of an assistant line).
3. Look up its input price in `{{GHM}}/loadout/kits/limit/budget/budget.bill/prices.json`: the `in` value under
   `models`, in dollars per million tokens.
4. Work out the return, in dollars, for each cache length. The write factors are in the same file:
   `write_5m_times_input` (1.25) and `write_1h_times_input` (2).
   ```
   return cost = context tokens x factor x input price / 1,000,000
   ```
5. Give the owner the two figures, and the pause length that decides between them: a 5-minute cache is lost after a
   short pause, a 1-hour cache after a longer one.

## Report

```
CONTEXT:  <tokens> tokens, model <model>
RETURN:   5-minute cache $<amount>; 1-hour cache $<amount> (prices of <date>)
pause:    <minutes> minutes lapses the cache: <5m | 1h | neither>
note:     a model switch costs the same return, in the new model's price
```

## Rules

- A pause shorter than the cache life costs nothing extra. Say so.
- Dollars come from the price file. Say which date it has.

## When

Price a long pause or a model switch before it happens, the dollars to write the session's whole context into the cache again, at the 5-minute and at the 1-hour rate, from the session's last request. Use when the owner plans a break of more than a few minutes, or a switch, and asks what the return costs. Reads only.
