---
name: symmetry-variants
description: Generates the subject-object swap, the polarity flip and the tense shift of each sentence and reports which sentences are invariant under the swap and which turn into a different claim. Use this whenever Max wants to stress a claim by reading its mirror forms side by side. Pairs with mirror-image, funhouse-mirror, metamorphic-test and pov-core.
---

# symmetry-variants

A **mutate** lens that applies three symmetry operations to every sentence, splitting it at its pivot verb:
- **swap**: object, pivot, subject;
- **flip**: "not" after an auxiliary, did/does/do not before a full verb, or an existing "not" removed;
- **tense**: is and was, will and did, -ed and -s exchanged.

A sentence whose pivot is a symmetric relation (correlates with, equals, matches) is SWAP-INVARIANT. Every other sentence becomes a DIFFERENT CLAIM when swapped, so ask which direction the evidence supports.

## The tool (ships with this skill)

`symmetry_variants.py`: pure stdlib on top of pov-core. Selftest 6/6. `variants(sentence)` is exported.

```
python symmetry_variants.py <file|text> [--json]
python symmetry_variants.py --selftest
from symmetry_variants import variants; variants("The dog bit the man.")["swap"]  # "The man bit the dog."
```

Example (pov-core probe text):

```
[symmetry-variants] (text) 7 sentences varied (0 without a pivot); 0 swap-invariant, 7 turn into a different claim when swapped
  - DIFFERENT CLAIM [wants] Max wants it fast. | swap: It fast wants max. | flip: Max does not want it fast. | tense: Max wanted it fast.
```

## Uses and limits

- The pivot is a heuristic (first auxiliary, known verb, or -s/-ed word), so swaps of long sentences are often ungrammatical. Read them as prompts, not prose.
- Tense shifts use a small irregular-verb table and plain -ed/-s rules.
- For negation graded by evidence use mirror-image; for flipping evaluative words use polarity-flip.
