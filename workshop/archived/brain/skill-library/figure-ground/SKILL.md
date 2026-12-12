---
name: figure-ground
description: Splits each sentence into its grammatical subject and its background, then counts which entities are always figure and which are only ever ground. Use this whenever Max reads a note and wants to see the background it never examines. Pairs with peripheral-vision, erase-the-center, negative-space and pov-core.
---

# figure-ground

A FOCUS lens of the point-of-view family (engine: pov-core). In each sentence the subject is the figure and the rest is ground. Across the whole text the lens counts which words are ever the subject and which only ever appear as background. Then it swaps: the most-mentioned ground word becomes the figure. The ground-only list is what the text leans on but never examines.

## The tool (ships with this skill)

```
python figure_ground.py --selftest
python figure_ground.py <note.md|text> [--json]
```
```python
from figure_ground import apply
v = apply(text); v["stats"]["only_ground"], v["stats"]["new_figure"]
```
Example: `[figure-ground] (text) 18 words are only ever ground (75% of the vocabulary); swapped figure 'backtest'`

## Uses and limits

- There is no parser. The subject is the words before the first verb-like token (auxiliaries, a common-verb list, -ed forms), and a leading if/when/because clause is skipped. Unusual sentences get the wrong split.
- Pronouns count as figures (we, they). Who "they" are is not resolved.
- Ground counts favour long sentences.
