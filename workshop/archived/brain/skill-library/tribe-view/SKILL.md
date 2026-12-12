---
name: tribe-view
description: Counts in-group (we, us, our) versus out-group (they, them, the crowd) language per sentence and the valence attached to each side, reporting the us-versus-them sentences and the sentiment gap. Use this whenever Max reads a note that talks about the market, other sessions or the crowd as a side. Pairs with framing-detector, polarity-flip, bias-mirror and pov-core.
---

# tribe-view

A VALUE lens of the point-of-view family (engine: pov-core). It shows the sides a text takes. In-group markers (we, us, our) and out-group markers (they, them, the crowd, the market, competitors, retail) are counted per sentence. Each sentence's valence (positive minus negative words) is credited to the side it names. The result is the mention ratio, the mean valence of us and of them, the gap (positive = flatters us and runs down them) and the sentences that set us against them.

## The tool (ships with this skill)

```
python tribe_view.py --selftest
python tribe_view.py <file|text> [--json]
```
```python
from tribe_view import apply
v = apply(note); v["stats"]["gap"], v["stats"]["us_vs_them"]
```

Example: `[tribe-view] (text) in:out mentions 2:2; valence us -1.00, them -1.00, gap +0.00 - even-handed; 0 us-versus-them sentences`

## Uses and limits

- "They" and "them" can mean things, not people. The lens counts them anyway. "US" and "U.S." are read as the country unless the whole sentence is in capitals.
- The valence lists are small and trading-flavoured. Sarcasm and negation ("not good") are not handled.
- Reads text and plans. A text with no group words is refused.
