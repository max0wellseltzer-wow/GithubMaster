---
name: liminal-view
description: Treats items in transition (half-done, pending, in flight, queued, blocked, draft) as their own category apart from done and not started, and counts them with their oldest age. Use this whenever Max asks for status and the answer hides a pile of half-finished work. Pairs with tree-status, finish-everything, promise-ledger and pov-core.
---

# liminal-view

An AROUND lens of the point-of-view family (engine: pov-core). Status reports usually sort work into done and to-do, so the threshold in between goes uncounted. This lens counts it. Every line, step or item is classed as LIMINAL (pending, in progress, WIP, draft, queued, running, waiting, blocked, staged, uncommitted, not yet, awaiting, on hold, unmerged...), DONE, NOT-STARTED or UNMARKED. Liminal markers win, so "not yet done" counts as in between. Items with an age column also name the oldest thing stuck in between.

## The tool (ships with this skill)

```
python liminal_view.py --selftest
python liminal_view.py <file|text|plan|items.json> [--json]
```
```python
from liminal_view import apply, classify
apply([{"name": "b", "status": "pending review", "age": 30}, ...])["stats"]   # liminal, done, not_started, oldest
```
Example: `[liminal-view] (text) 2 of 4 in transition (50% of the marked); done 1, not started 1`

## Uses and limits

- State is read from words, not from git or a scheduler, so a line that says "done" counts as done even when it is not. Pair the lens with tree-status for the real state.
- Text is read line by line when it has 3+ lines, and sentence by sentence otherwise.
- UNMARKED means no state word was found. It does not mean not started.
