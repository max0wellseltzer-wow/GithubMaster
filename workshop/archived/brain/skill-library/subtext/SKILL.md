---
name: subtext
description: Maps indirect requests and politeness forms in a text (could you, it would be nice if, I wonder whether) to the plain directive each one implies. Use this whenever Max reads a message and wants the requests hidden in its polite phrasing spelled out. Pairs with plain-terms, read-as-human, max-lexicon and pov-core.
---

# subtext

A SUBCONSCIOUS lens of the point-of-view family (engine: pov-core). Polite and indirect forms carry orders without looking like orders: "could you rerun it", "it would be nice if the cache were fresh", "the report is a bit messy". This lens reads the text as a list of directives instead of a conversation, mapping each conventional indirect form to the imperative it carries and counting the softeners wrapped around it.

## The tool (ships with this skill)

```
python subtext.py --selftest
python subtext.py <file|text> [--json]
```
```python
from subtext import apply
[f["directive"] for f in apply("message.txt")["findings"]]
```
Example: `[ability question] "Could you possibly rerun the backtest when you get a chance" -> DO: Rerun the backtest (softeners: 2)`

Forms: ability question, would-you-mind, wish, wonder, suggestion, consider, worth-it, want, reminder, third-party want, complaint.

## Uses and limits

- Pattern-based. A real question ("can you see the file?") is also read as a request.
- Complaints are caught only for a fixed list of problem adjectives (slow, messy, stale, flaky...).
- Sarcasm and irony are invisible to it.
