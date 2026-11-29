---
name: novelty-meter
description: Measure whether a generator has run dry - for an ordered list of generated candidates (name + description) compute each one's max similarity to everything before it (and optionally to the existing skill library), a rolling novelty rate over a window, and flag EXHAUSTED when the rolling near-duplicate share stays above a threshold for k consecutive windows. Use this whenever Max asks for "N more" ideas/skills/prompts, during or after a generative wave, when outputs start to feel samey, or to honor "be upfront when you run out". Pairs with collision-registry, rule-miner, skill-finder and cambrian.
---

# novelty-meter

Max asks for many ideas and wants to be told honestly when they stop being new. This turns that into a number: each candidate gets its nearest earlier neighbour (collision-registry's word-shingle Jaccard), is marked DUP at sim >= 0.4, and a sliding window tracks the share of new material. EXHAUSTED fires only after the dup share stays above the limit for k windows in a row, so one burst of near-copies does not trip it.

## The tool (ships with this skill)

`novelty.py` - pure stdlib + sibling skills (collision-registry, skill-finder), selftest 8/8:

```
python novelty.py candidates.jsonl                 # {"name","description"} per line, or a .json list
python novelty.py ideas.txt --library              # "name: desc" lines; also compare to ~/.claude/skills
python novelty.py --skills --quiet                 # the library itself, in SKILL.md mtime order
python novelty.py FILE --window 10 --exhaust 0.5 --k 3 --dup 0.4
from novelty import measure                         # measure(cands, library=[(name, text)], ...)
```

## Scope leash (merged from scope-leash)

Novelty compares each item with the earlier items. `scope_drift(prompt, cands)` compares each item with **the ask**: the share of its vocabulary that comes from the prompt, as a rolling mean. It flags DRIFTED at the item where a run slides off-topic, for example "reproduction" skills sliding into general physics after "skills that simply fascinate you" on 10-14. A run can be novel and still off the leash, so check both.

## Uses and limits

When it says EXHAUSTED, report it ("the last 10 ideas are mostly rewordings") instead of padding the list. Similarity is word overlap, so an idea reworded in new vocabulary passes as novel, and short one-line descriptions score noisily. Raise `--dup` or `--window` for those. Long texts work the other way. Full skill descriptions rarely exceed 0.2 even for sibling skills, so use `--dup 0.15` on them. With that setting, the live library run on 2026-10-15 found 3 near-dups in 235 and was not exhausted. `--skills` orders by file modification time, which an edit resets, so treat it as a rough history of the library.
