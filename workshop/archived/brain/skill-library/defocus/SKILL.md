---
name: defocus
description: Replace specifics in a text (numbers, names, sources, times) with category tokens to expose the bare argument skeleton and count how much was specific. Use this whenever Max wants to see whether an argument still holds once its impressive details are blurred out. Pairs with smuggled-premise, plain-terms and doubt-mind.
---

# defocus

An OBLITERATE lens of the point-of-view family (engine: pov-core). Precise numbers and named sources lend a text authority whether or not the reasoning holds. This lens blurs them into tokens (`<NUM> <PCT> <BPS> <MONEY> <DURATION> <TIME> <NAME> <SOURCE>`) and tags each sentence as 'argues' (it still has a because/so/if/will/never/better-type claim word), 'details only' (it had specifics and nothing else), or 'plain'. The skeleton is the argues-sentences after blurring, which is what remains to be judged on its logic.

## The tool (ships with this skill)

```
python defocus.py --selftest
python defocus.py <file|text> [--json]
```
```python
from defocus import apply
v = apply(pitch_text); print(v["stats"]["skeleton"]); v["stats"]["specificity"]
```
Example: `[argues] We will obviously launch the new screener <TIME> because the backtest <NAME> was <NUM> and it never lost.`

## Uses and limits

- Names are found by capitalization. A capitalized word that opens a sentence is kept, so 'Alpaca fills beat ...' keeps Alpaca. Common words capitalized mid-sentence get blurred.
- 'Argues' is a keyword test, not logic. Use doubt-mind or smuggled-premise on the skeleton.
