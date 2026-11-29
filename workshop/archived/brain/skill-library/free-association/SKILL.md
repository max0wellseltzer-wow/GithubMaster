---
name: free-association
description: Chains associations from a text's key terms through a word co-occurrence (PMI) matrix built over Max's past prompts and lists each chain and where it lands. Use this whenever Max is stuck on a topic and wants the words his own history links to it. Pairs with default-mode-wander, intrusive-thought, word-sex and pov-core.
---

# free-association

A **subconscious** lens: it lets Max's own past wording do the associating. Every sentence of the prompt archive is a co-occurrence window. Word pairs seen together in at least 2 windows get a PMI score, damped by log2(1 + count) so two-hit rarities and typos do not dominate. From each key term of the subject a chain steps greedily to the strongest unvisited partner, five steps by default. The landing word, and whether it is new to the subject, shows where his history drifts from this topic.

## The tool (ships with this skill)

`free_association.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`. The corpus defaults to `C:/Autotrade/MAX_PROMPTS_*.md` (read-only; the root can be set with the `AUTOTRADE_ROOT` environment variable). Options: `--opt corpus=<file|dir|glob|literal text>`, `--opt steps=5`, `--opt seeds=4`, `--opt min_co=2`.

```
python free_association.py "the screener rules keep failing"
python free_association.py --selftest
```
```
from free_association import apply, cooccur, chain
```
Example (real archive): `rules -> card -> sha-logged -> capsule -> required -> kernel  lands on 'kernel' (NEW to this text)`

## Uses and limits

- Use it when a topic is stuck, to see what Max's own words connect it to. default-mode-wander jumps whole prompts. This lens walks single words.
- Max often writes without capitals after full stops, so a whole prompt can become one window and links get coarse.
- A key term absent from the archive gets no chain and is listed under "no history". Greedy chains are deterministic, not a sample of all paths.
