---
name: depth-of-field
description: Sort every sentence of a text into in-focus, foreground and background by its word overlap with the stated ask (first line or given ask). Use this whenever Max wants to see which parts of a reply actually answer the question asked. Pairs with scope-creep-check, read-as-human and rack-focus.
---

# depth-of-field

A FOCUS lens of the point-of-view family (engine: pov-core). The ask sets the focal plane. Each sentence is placed by how many content-word stems it shares with the ask: two or more shared, or half the ask's words, means in focus; one shared means foreground; none means background. The summary gives the share of words in focus, which is a quick measure of how much of a reply answers the question.

## The tool (ships with this skill)

```
python depth_of_field.py --selftest
python depth_of_field.py <file|text> [--opt "ask=how long does the cache rebuild take"] [--json]
```
```python
from depth_of_field import apply
apply(reply_text, ask="what are the costs in bps")["findings"]   # sorted in-focus first
```
Example: `[depth-of-field] (text) ask 'How long does the cache rebuild take?': 67% of words in focus, 33% in the background`

## Uses and limits

- Overlap uses 5-letter stems, not meaning. A synonym-only answer ("15 hours" to "how long") can land in the foreground, and an off-topic sentence that repeats the ask's words lands in focus.
- With no ask given, the first sentence is used. That only works when the text opens with its question.
