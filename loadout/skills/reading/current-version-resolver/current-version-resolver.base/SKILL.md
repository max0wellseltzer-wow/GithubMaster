---
name: current-version-resolver
description: Decides which of two values for one fact is current, by evidence in a fixed order. Use when notes or docs disagree, a newer note contradicts an older one, or asked 'which version is current'.
---

# Current version resolver

Two passages disagree. Do not pick the one you read first. Decide by evidence, in this order, and stop at the
first step that settles it.

## Steps

1. Quote both passages with their file and line numbers. Write each value next to its quote.
2. Look for a correction or retraction. Grep both files and their folder:
   ```bash
   grep -n -i "corrects\|retracts\|replaces\|supersedes\|correction\|->" <files>
   ```
   If one passage says it fixes or replaces the other, that one is current.
3. Look for a source that says it tightens or updates the other. A newer measurement of the same thing beats an
   older one.
4. Compare dates written in the text. A file number is not a date. Use the date the text states.
5. Decide:
   - If one step settled it, answer with the current value and name the other passage and its file.
   - If nothing settles it, give both values, say which one you cannot rule out, and say what would settle it.

## Report

```
CURRENT:  <value>   (<file>:<line>, settled by: correction | replacement | date)
OLDER:    <value>   (<file>:<line>)
open:     none | <what would settle it>
```

## Rules

- Retrieval does not drop older versions. The older one stays in the source; say it is older.
- Never average two values or pick the middle one.

## When

When two passages give different values for one fact, decide which one is current by evidence in a fixed order (correction or retraction notes, a source that replaces the other, dates) and name the one not used. Use when notes or docs disagree, a newer note contradicts an older one, or someone asks which version is current.
