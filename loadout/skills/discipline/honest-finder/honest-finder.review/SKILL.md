---
name: honest-finder-review
description: Audits an existing 'best X' or 'biggest effect' result and labels it HYPOTHESIS, JUDGED or NOT JUDGED. Use when shown a top-ranked setting or feature and asked whether to adopt it. Reads only.
---

# Honest finder (review)

A ranked list from a search is a selection, not a result, unless someone counted the tries and checked
them against chance. This audits one such result and says what it is.

## Steps

1. Ask the user for the search: the script or the command that produced the ranking, and its output. If the
   user only has the winner, ask for the full table of scores.
2. Count the tries: the number of candidates in the table. This is k. If you cannot count them, write
   `k unknown` and go on.
3. Look for a null: a run on shuffled labels or shuffled rows, or any control the author made. If there is
   none, you cannot judge the winner.
4. If a null exists and k is known, save the scores and null as JSON, and run:
   `python3 -B {{GHM}}/loadout/skills/discipline/honest-finder/finder_null.py <scores.json>`
5. Check whether the winner was tested on data the search did not use. If yes, name that test and its result.
6. Give the label in the shape below.

## Label shape

```
FINDER: <name or command>   k=<count or unknown>
NULL:   <found: its value | none>
VERDICT: JUDGED beats null at 0.05/k | NOT BEATEN | NOT JUDGED (no null) | HYPOTHESIS only (no new data)
ADOPT:  no - the winner is a hypothesis to pre-register and test on new data
```

## Rules

- Do not adopt a winner in this review. Only report what it is.
- A winner with k unknown is NOT JUDGED.
- Keep your reply to the label and the one test that would settle it.

## When

Audit an existing "best X", "most useful Y" or "biggest effect" result - find how many tries produced it, whether a matched null was run, and whether the winner was tested on new data - then label it HYPOTHESIS, JUDGED or NOT JUDGED. Use when someone shows a top-ranked setting or feature and asks whether to adopt it. Reads and runs a check only; changes nothing.
