---
name: stale-sweep-report
description: List every vault note that has passed its stale_after date or was never verified, with its age and the check that is missing, so an out-of-date finding is not relied on. Use before a review of a notes vault, before citing an old note, or when someone asks "what is out of date". Reads only; changes nothing.
---

# Stale sweep (report)

A note past its review date, or never checked, still looks as good as a fresh one. This lists the ones to check
before anyone relies on them.

## Steps

1. Find the notes: `find <vault> -name "*.md" -not -name "VAULT.md"`.
2. Run the provenance check on them:
   `python3 -B {{GHM}}/loadout/skills/vault/provenance-note/provenance_lint.py check <note.md> <note.md> ...`
3. Keep only the lines that say `stale since` or `UNVERIFIED`. Each note with either is a sweep item.
4. Sort the items: stale first, oldest first; then unverified, by date.
5. Report in the shape below.

## Shape

```
SWEEP: <n> stale, <m> unverified, of <total> notes
STALE:      <note>  stale since <date>  (<days> days)
UNVERIFIED: <note>  <date>
```

## Rules

- Read only. Do not mark anything verified or extend a date.
- A note with a FAULT is listed under FAULT, not here. Check it with provenance-note-check.
- If the sweep is empty, say `SWEEP: none` and stop.
