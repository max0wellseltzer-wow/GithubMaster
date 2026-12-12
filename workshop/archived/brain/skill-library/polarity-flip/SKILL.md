---
name: polarity-flip
description: Flips every evaluative word in a text to its antonym and reports the valence balance before and after plus the sentences that carry no valence at all. Use this whenever Max reads an upbeat or gloomy verdict and wants it re-read with the tone reversed. Pairs with mirror-image, symmetry-variants, framing-detector and pov-core.
---

# polarity-flip

A DISTORT lens of the point-of-view family (engine: pov-core). Every word in a fixed antonym lexicon is flipped, keeping its case: good to bad, never to always, lost to won, rose to fell. The lens reports each flipped sentence with its valence before and after, plus the sentences with no evaluative word, which a flip leaves unchanged. If the flipped text reads just as convincingly, the tone was doing the arguing.

## The tool (ships with this skill)

```
python polarity_flip.py --selftest
python polarity_flip.py <note.md|text> [--json]
```
```python
from polarity_flip import apply
v = apply(text); v["stats"]["valence_before"], v["stats"]["invariant_sentences"]
```
Example: `[polarity-flip] (text) 11 words flipped in 6 of 7 sentences; valence +0 becomes +0`

## Uses and limits

- Lexicon-bound. About 40 valenced pairs and 12 direction pairs (rise/fall, more/less) that flip with no valence. Words outside the lexicon do not flip.
- Context is ignored. "Not bad" becomes "not good", and an idiom flips word by word.
- Some words are valenced by context (cheap, small). The lexicon picks one reading.
