---
name: genre-shift
description: Renders a text into a genre template such as an incident report or a lab notebook, fills its slots by cue words and lists the empty slots and the sentences that fit nowhere. Use this whenever Max reads a note and wants to know what a postmortem or experiment write-up would demand of it. Pairs with negative-space, receipt-report, read-as-spec and pov-core.
---

# genre-shift

A VANTAGE lens of the point-of-view family (engine: pov-core). The text is poured into a genre template: an incident report (root cause, impact, timeline, action items, lessons), a lab notebook (hypothesis, method, result, conclusion, caveats) or a recipe (ingredients, steps, serving, warnings). A sentence fills every slot whose cue words it matches. Empty slots are what that genre would demand and the text never says. The lens also scores all three genres and names the one the text fits best.

## The tool (ships with this skill)

```
python genre_shift.py --selftest
python genre_shift.py <note.md|text> [--opt genre=incident|lab|recipe] [--json]
```
```python
from genre_shift import apply
v = apply(text, genre="lab"); v["stats"]["empty"], v["stats"]["best"], v["stats"]["fit"]
```
Example: `[genre-shift] (text) as an incident, 0 of 5 slots empty (none), 1 sentences fit nowhere; best-fitting genre incident`

## Uses and limits

- Slots are filled by cue-word regexes, not by understanding. A slot counts as filled when a cue word appears, even if the sentence does not really answer it.
- Three genres ship. Adding one means adding a slot list to GENRES.
- A lab-notebook reading of a backtest note is paper-only.
