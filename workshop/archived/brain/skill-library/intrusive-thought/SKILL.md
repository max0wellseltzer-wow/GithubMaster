---
name: intrusive-thought
description: Finds the phrases that recur across the most separate prompts or sections (document frequency of 2-4 word phrases) and when each first and last appeared. Use this whenever Max wants to know which idea keeps coming back across his prompts. Pairs with transcript-miner, free-association, max-lexicon and pov-core.
---

# intrusive-thought

A **subconscious** lens: it finds the thought that will not leave. The corpus is cut into separate documents (one per `### ` prompt, else `---` sections, paragraphs or sentences). Every 2-4 word phrase that does not start or end on a stop word is counted once per document. A shorter phrase that always rides inside a longer one is dropped. Each phrase in 3 or more documents gets its share, its first and last appearance, and RETURNS: how often it comes back after an absence. A thought that recurs widely and keeps returning is intrusive.

## The tool (ships with this skill)

`intrusive_thought.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`. Options: `--opt corpus=<file|glob>` (instead of the subject), `--opt min_docs=3`, `--opt top=12`.

```
python intrusive_thought.py x --opt "corpus=C:/Autotrade/MAX_PROMPTS_*.md"
python intrusive_thought.py --selftest
```
Example (real archive, 148 prompts): `'keep going' in 14/148 documents (9%), first #52, last #142, returns 7x after absence`

## Uses and limits

- Use it on the prompt archive, a session ledger or a set of mailbox posts to see which demand or worry keeps coming back. That is often the unmet need behind it (here, "keep going, don't stop").
- It counts exact phrases. A reworded return of the same idea is not linked, which is free-association's or default-mode-wander's job.
- Boilerplate (pasted headers, "pasted content") recurs too, so read the list with the corpus in mind.
