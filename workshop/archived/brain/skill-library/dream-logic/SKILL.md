---
name: dream-logic
description: Recombines the subjects and predicates of a text's sentences into new dream sentences and keeps only those that a co-occurrence bridge elsewhere in the text makes plausible. Use this whenever Max wants unstated but plausible hypotheses hidden inside his own notes. Pairs with word-sex, cross-breed, free-association and pov-core.
---

# dream-logic

A **subconscious** lens: it does to a note what a dream does to a day. Each sentence is cut at its first verb into a short subject and a predicate. Every subject is joined to every other sentence's predicate. A dream is kept only if a third sentence mentions a content word from each half, so the text already links them without ever stating the dream. Kept dreams are ranked by how many such bridges they have.

## The tool (ships with this skill)

`dream_logic.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`. Options: `--opt min_bridge=1`, `--opt top=12`.

```
python dream_logic.py notes.md --kind text
python dream_logic.py --selftest
```
```
from dream_logic import apply, split   # split(sentence) -> (subject, predicate, subject words, predicate words) or None
```
Example (real memory note): `DREAM "The drawdown reduction needs uncorrelated STREAMS (trend + carry + mean-reversion), not more alts."  (subject of #11 + predicate of #17; bridged by #10, #14)`

## Uses and limits

- Use it on a research state note or a session summary to surface hypotheses worth a cheap test. A dream is a question, never a finding.
- The verb cut is heuristic (a verb list, then the first -s/-ed word). Subjects longer than 8 tokens and predicates longer than 16 are skipped, so run-on bullets drop out.
- A bridge is shared words, not shared meaning, so many kept dreams are nonsense and need a human eye. Paper-only where trading-related.
