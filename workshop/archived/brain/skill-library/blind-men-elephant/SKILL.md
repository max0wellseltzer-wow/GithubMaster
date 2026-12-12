---
name: blind-men-elephant
description: Merges several partial descriptions of one thing into the union of their parts and lists, for each source, the parts only it saw and the parts it alone misses. Use this whenever Max has several sessions or reports that each describe part of the same system. Pairs with rashomon, second-source, crossmatch and pov-core.
---

# blind-men-elephant

A PLURAL lens of the point-of-view family (engine: pov-core). Every source touched a different part of the elephant. Each source's parts are its content words, lightly stemmed. The whole is their union, ranked by how many sources saw each part. For each source the lens reports its coverage, the parts only it saw (its unique contribution) and the parts it misses that the most other sources saw (its biggest blind spot). It also reports the core every source shares.

## The tool (ships with this skill)

```
python blind_men_elephant.py --selftest
python blind_men_elephant.py <file|text|json> [--kind items] [--json]
```
Sources are text blocks split on blank lines (`Name: ...` labels a block), a list of strings, or items with a `text` field. A `.json` file holding such a list is read as that list (`--kind items` forces it for any file name).
```python
from blind_men_elephant import apply
apply([{"source": "cloud", "text": open("a.md").read()}, {"source": "pc", "text": open("b.md").read()}])
```
Example: `Trunk: sees 6/14 parts (43%); only it saw ['flexible', 'long', 'snake']; it misses ['mov', 'fan', 'flat']`

## Uses and limits

- Parts are words, not concepts. Synonyms ("cache" and "store") count as different parts, and the stemmer is crude.
- It shows coverage, not truth. Where sources disagree about the same part, use rashomon.
