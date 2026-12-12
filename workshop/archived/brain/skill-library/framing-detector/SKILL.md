---
name: framing-detector
description: Counts gain versus loss framing per sentence and rewrites each framed sentence the other way, with percentages complemented, to show the same fact in the opposite frame. Use this whenever Max reads a result write-up or a pitch and wants to see the other frame. Pairs with polarity-flip, mirror-image, gut-check and pov-core.
---

# framing-detector

A **distort** lens aimed at one bias: the same fact reads differently as a gain or as a loss. A paired lexicon (win/lose, profit/loss, survive/fail, keep/lose, hit/miss, pass/fail...) counts each sentence's gain and loss words. The reframe swaps every framed word for its twin and complements each unsigned percentage within four words of one (90% survive becomes 10% fail, lost 30% becomes kept 70%). The text's tilt is (gain - loss) / (gain + loss).

## The tool (ships with this skill)

`framing_detector.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`.

```
python framing_detector.py writeup.md
python framing_detector.py --selftest
```
```
from framing_detector import apply, reframe   # reframe(sentence) -> (rewritten, gain words, loss words, complemented %)
```
Example: `GAIN  #2 (+1/-0) "90% of the strategies survive the holdout." -> "10% of the strategies fail the holdout."  [90%->10%]`

## Uses and limits

- Use it on a result write-up, a pitch or a decision note, and read the reframed sentence aloud before deciding. polarity-flip reverses all tone. This lens only swaps gain/loss frames and keeps the facts equal.
- Word swaps are not grammar. Some reframes read awkwardly, and a word like "right" in "right now" is a false frame.
- Signed changes (-79%) and percentages far from a framed word are left alone. A percentage that is not a share of a whole can still be complemented wrongly, so check those by eye. Paper-only where trading-related.
