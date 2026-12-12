---
name: strip-adjectives
description: Removes adjectives and adverbs from a text and reports the residual factual content ratio per sentence and the most decorated sentence. Use this whenever Max reads a glowing result note and wants the facts without the varnish. Pairs with plain-terms, squash, lens-flare and pov-core.
---

# strip-adjectives

An OBLITERATE lens of the point-of-view family (engine: pov-core). It removes every adjective and adverb and shows each sentence bare. For each sentence it reports the share of content words left, and it names the sentence that was mostly decoration. Numbers always stay, because they are counted as facts.

## The tool (ships with this skill)

```
python strip_adjectives.py --selftest
python strip_adjectives.py <note.md|text> [--json]
```
```python
from strip_adjectives import apply
v = apply(text); v["stats"]["residual_ratio"], v["stats"]["most_decorated"]
```
Example: `[strip-adjectives] (text) residual factual content 71%: 11 adjectives/adverbs removed from 7 sentences`

## Uses and limits

- There is no part-of-speech tagger. The lens uses a lexicon, -ly adverbs and adjective suffixes (-ous -ful -ive -able -ible -less -ish -ic), minus a list of nouns with those endings. Some nouns (objective, metric) and some adjectives (red, flat) are misread.
- A modifier can carry the fact itself ("daily bars", "negative return"). Read the bare text before you throw a word away.
