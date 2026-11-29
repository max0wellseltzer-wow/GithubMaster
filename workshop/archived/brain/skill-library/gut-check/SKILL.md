---
name: gut-check
description: Scores each sentence's emotional valence and arousal from a word lexicon against its fact markers and sorts the text into feeling, fact, mixed and neutral sentences. Use this whenever Max writes or reads a verdict in the heat of a result and wants feeling separated from fact. Pairs with skeptic-eye, polarity-flip, pressure-marker and pov-core.
---

# gut-check

A **subconscious** lens: it reads the feeling under the words. A small hand lexicon (about 90 words) gives valence (-1 to +1) and arousal (0 to 1). A negator flips the valence, and exclamation marks and ALL-CAPS words add arousal. Each sentence's feeling score is set against its fact markers (numbers with units, files, sources, measurement verbs). The sentence is then labelled FEELING, FACT, MIXED or NEUTRAL, and the whole text gets a circumplex mood: excited, tense, calm-content or low.

## The tool (ships with this skill)

`gut_check.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`. `--opt feel=0.6` sets the feeling threshold.

```
python gut_check.py verdict.md
python gut_check.py --selftest
```
```
from gut_check import apply, score   # score(sentence) -> {feel, fact, valence, arousal, words}
```
Example (shared probe): `[gut-check] (text) 2 feeling, 2 fact, 1 mixed, 2 neutral of 7; mood tense (valence -0.10, arousal 0.62); hottest #1`

## Uses and limits

- Use it on a verdict written right after a result, and re-read the FEELING sentences before acting on them. skeptic-eye grades evidence. This lens measures heat.
- The lexicon is small and English-only. Sarcasm, domain words ("crash" as a market event) and words outside the list are misread or missed.
- Negation only looks one word back.
