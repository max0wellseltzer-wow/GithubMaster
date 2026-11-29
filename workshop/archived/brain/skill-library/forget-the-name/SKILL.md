---
name: forget-the-name
description: Replaces proper nouns with placeholders and splits the judgments of a text into ones that keep their evidence and ones that rest only on a name. Use this whenever Max reads a verdict that leans on who said it or which vendor it came from. Pairs with skeptic-eye, source-labels, smuggled-premise and pov-core.
---

# forget-the-name

An OBLITERATE lens of the point-of-view family (engine: pov-core). Every proper noun becomes Entity-A, Entity-B and so on. Each sentence that carries a judgment (an evaluative word) is then sorted three ways. It is name-driven when it names someone but gives no number or because-clause. It is evidenced when it names someone and gives evidence. It is unnamed when no name appears at all. Name-driven judgments are the ones that would lose their force if you forgot who was speaking.

## The tool (ships with this skill)

```
python forget_the_name.py --selftest
python forget_the_name.py <note.md|text> [--json]
```
```python
from forget_the_name import apply
v = apply(text); v["stats"]["name_driven_share"], [f["what"] for f in v["findings"]]
```
Example: `[forget-the-name] (text) 1 of 4 judgments rest on a name with no evidence; 3 proper nouns masked`

## Uses and limits

- Proper nouns are found by heuristic: a capital in mid-sentence, CamelCase, ACRONYMS, or a sentence opener the text never writes in lower case. Common sentence openers can slip in.
- The evaluative lexicon is small and in English. Sarcasm and judgments made without such a word are missed.
- Any number counts as evidence, even an irrelevant one.
