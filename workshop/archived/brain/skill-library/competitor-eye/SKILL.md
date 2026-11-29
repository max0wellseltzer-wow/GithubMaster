---
name: competitor-eye
description: Sorts a plan's assets into easy-to-copy items and moat items by scoring each for public, generic or off-the-shelf markers against proprietary data, accumulated history, network and scar markers, and names the thinnest moat. Use this whenever Max asks what a rival could clone tomorrow or what in a venture is actually defensible. Pairs with pov-core, keystone-find, demand-scan and blind-spot-sweep.
---

# competitor-eye

A **persona** lens: the plan is read by a rival who wants to copy it. Every step or item is scored for copy markers (public data, vendor feeds, standard tools, generic actions) against moat markers (our own accumulated record, private data, years spent, scars, relationships). An item with no moat marker counts as copyable, because the moat has to be proven. The output is the copyable list, the moat list and the thinnest moat.

## The tool (ships with this skill)

`competitor_eye.py` - pure stdlib on pov-core, selftest 7/7. Reads `plan`, `items` and `text`.

```
python competitor_eye.py plan.md            # or a literal "- step\n- step" list
python competitor_eye.py --selftest
```
```
from competitor_eye import apply            # apply(subject, kind=None) -> view dict
```
Example: `[competitor-eye] (plan) 5/6 items a rival copies in a week; 1 moat item(s); thinnest moat #4 (score the forward record, net +3)`

## Uses and limits

- Use it on venture pages, strategy write-ups and roadmaps before pricing or pitching anything.
- It uses word lists, so a moat that is never named in words (for example tacit skill) cannot be seen. A moat word used loosely ("our screener") is over-credited.
- "Copyable in a week" is a label, not a measured time.
- Paper-only: it judges a description, not a market.
