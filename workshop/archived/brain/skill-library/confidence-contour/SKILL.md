---
name: confidence-contour
description: Grades the certainty words of every sentence (hedges to boosters) into five levels and draws a sentence-by-sentence heat strip with the steepest confidence jumps. Use this whenever Max reads a note or report and wants to see where it suddenly gets sure of itself. Pairs with calibration-check, skeptic-eye, mood-lens and pov-core.
---

# confidence-contour

An EPISTEMIC lens of the point-of-view family (engine: pov-core). Instead of reading what a text says, it reads how sure the text sounds while saying it, sentence by sentence. Booster words (obviously, never, guaranteed) and hedge words (maybe, somehow, might) are weighted, summed and clipped into five levels, drawn as a one-glyph-per-sentence strip so the turns from doubt to certainty stand out.

## The tool (ships with this skill)

```
python confidence_contour.py --selftest
python confidence_contour.py <file|text> [--json]
```
```python
from confidence_contour import apply
v = apply("notes.md"); v["stats"]["strip"]          # e.g. '#_-_-_#'
```
Example: `[confidence-contour] (text) strip [#--_-__] over 7 sentences; mean level -0.29; peak s0 certain; biggest jump -4`

Levels: doubtful `_`, hedged `.`, neutral `-`, firm `=`, certain `#`. It also flags sentences at the certain level that carry no number.

## Uses and limits

- A fixed word lexicon, not a model of tone. Sarcasm, negated boosters ("not obviously") and domain words that happen to be hedges ("about the API") are misread.
- It measures how confident the text sounds, not whether that confidence is earned; use calibration-check or evidence-only for that.
