---
name: edit-distance
description: Measure how many edits turn one string into another (Levenshtein, or OSA counting an adjacent swap as one edit), get the actual edit script, a 0-1 similarity, and the closest match from a list. Use this whenever Max needs fuzzy matching of names/symbols/titles, typo correction (APPL -> AAPL), dedup of near-identical strings, or asks "which of these is closest to X?". Pairs with candidate-then-gate and clone-check.
---

# edit-distance

Two strings that are "nearly the same" need a number before you can act on it. Edit distance is the minimum number of insertions, deletions and substitutions that turns one into the other. The OSA variant also counts an adjacent swap ("teh" -> "the") as a single edit, which suits human typos. This returns the number, the edit script itself, a similarity score, and a best-match lookup. You can check the script by applying it: it rebuilds the target exactly.

## The tool (ships with this skill)

`edit_distance.py` - pure stdlib, selftest 7/7:

```
from edit_distance import distance, script, apply_script, similarity, best_match
distance("kitten", "sitting")              # 3
distance("teh", "the", transpositions=True)  # 1
best_match("APPL", ["MSFT", "AAPL", "AMZN"])   # ("AAPL", 1)
python edit_distance.py --selftest
```

## Uses

Use it for fuzzy ticker or name lookup, correcting a typo'd symbol, deduping near-identical records, and matching titles across sources (a cheap first pass before a stricter `candidate-then-gate` check). It's O(len a × len b), so use it to compare names and labels, not whole documents.
