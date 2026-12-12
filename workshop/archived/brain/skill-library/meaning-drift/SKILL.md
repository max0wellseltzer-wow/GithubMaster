---
name: meaning-drift
description: Applies seeded one-word mutations to a text in sequence and tracks lexical drift against meaning flips from negations and changed numbers. Use this whenever Max edits a rule or claim in small steps and wants to know when it stopped meaning the same thing. Pairs with edit-distance, mutation-forge, metamorphic-test and pov-core.
---

# meaning-drift

A MUTATE lens of the point-of-view family (engine: pov-core). The text is mutated one word at a time with seeded edits: swap two neighbours, delete, replace, negate, or scale a number by ten. After each step the lens measures two distances from the original, content-word drift and word-order drift. It also raises two meaning flags: negation parity flipped, or a number changed. The key output is the blind steps, where meaning flipped while the word distance stayed under 0.2. Those show how far a small-looking edit can move a rule.

## The tool (ships with this skill)

```
python meaning_drift.py --selftest
python meaning_drift.py <note.md|text> [--opt steps=12 --opt seed=1 --opt ops=negate,swap] [--json]
```
```python
from meaning_drift import apply
v = apply(rule_text, steps=20, seed=1); v["stats"]["first_flip"], v["stats"]["blind_steps"]
```
Example: `[meaning-drift] (text) after 12 one-word edits word drift is 0.14; meaning first flipped at step 2; 9 steps flip meaning under 0.2 word drift`

## Uses and limits

- The meaning flags cover only negation and numbers. A swapped subject and object or an antonym replacement changes meaning without a flag.
- Mutations are random, not adversarial. Use mutation-forge for targeted edits to code.
- Only the first 80 tokens are mutated.
