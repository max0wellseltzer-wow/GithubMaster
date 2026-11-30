---
name: squash
description: Compresses a text to a word budget by keeping the highest-weight content words and reports which sentences survive, which are lost and which numbers vanish. Use this whenever Max wants to know what a long note really says at 25 words. Pairs with token-thrift, plain-terms, lens-flare and pov-core.
---

# squash

A **scale** lens that crushes a text to a word budget. Each sentence becomes telegraphese, keeping only its content words and numbers. Each word is weighted by how often the text repeats it, with a bonus for numbers, and the sentences with the heaviest words are kept until the budget runs out. What survives the squash is what the text is actually about. A sentence marked LOST is one the text itself does not lean on.

## The tool (ships with this skill)

`squash.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python squash.py <file|text> [--opt n=25] [--json]
python squash.py --selftest
from squash import apply; apply(open("note.md").read(), n=40)
```

Example (pov-core probe text):

```
[squash] (text) at 25 words 4 of 7 sentences survive, 0 bruised, 3 lost; 0 numbers dropped
  - squashed to 25 words: obviously launch new screener next week backtest Sharpe 3.4 never lost / Max wants fast / data came TradingView revises recent bars / Costs small maybe 5 bps
```

A sentence SURVIVES when at least half of its content words are kept, is BRUISED when some are kept, and is LOST when none are. Numbers left out of the squash are listed separately.

## Uses and limits

- Frequency is a heuristic for importance. A key point stated once in plain words can be lost while a repeated aside survives.
- The squash is extractive telegraphese, not a written summary. Use it to see the emphasis, not to replace the text.
- Sentence splitting comes from pov-core and can break on unusual punctuation.
