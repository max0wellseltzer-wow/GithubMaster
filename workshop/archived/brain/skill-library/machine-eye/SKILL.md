---
name: machine-eye
description: Read a text the way a parser does, with token counts, sentence-split disagreements, ambiguous pronouns and quantifiers taken literally. Use this whenever Max writes a prompt, rule or spec that a machine or another Claude will read literally. Pairs with read-as-code, literal-execution and second-person-mirror.
---

# machine-eye

A **sense** lens that reads text as a machine reads it, with no world knowledge and no charity. It reports:

- word count and an estimated sub-word token count;
- periods that could be an abbreviation or a sentence end;
- pronouns with two or more candidate antecedents;
- quantifiers a literal reader takes as universal (never, always, all);
- time words with no date to anchor them (next week, recent, again);
- bare numbers with no unit.

## The tool (ships with this skill)

```
python machine_eye.py <file|text> [--json]
python machine_eye.py --selftest
```

```python
from machine_eye import apply
v = apply("The cache feeds the screener. It failed.")
```

Example finding: `AMBIGUOUS 'it' in s2: 2 candidates, e.g. ['cache', 'screener']`

## Uses and limits

- The token count is an estimate (about 4 characters a token), not a real tokenizer.
- Antecedent candidates are crude noun-like words, so the lens over-reports ambiguity rather than missing it.
- It flags what a literal reader could misread, not what a careful human would.
