---
name: provenance-note-check
description: Checks vault notes' provenance headers and lists missing fields or stale notes. Use before relying on a note or reviewing a vault, or asked 'where did this come from' or 'can I trust this'.
---

# Provenance note (check)

A note is only as good as its header says. This runs the same check on any note or set of notes, and reports
which fields fail, without changing a line.

## Steps

1. Pick the notes: one path, or every note in a folder. For a folder, list them with
   `find <folder> -name "*.md" -not -name "VAULT.md"`.
2. Run the check on them:
   `python3 -B {{GHM}}/loadout/skills/vault/provenance-note/provenance_lint.py check <note.md> <note.md> ...`
3. Read each line. One note per line: `ok`, or a list of FAULT and WARN items.
4. Report in the shape below. Put FAULT notes first.
5. For each FAULT, say what the author must add. Do not add it yourself: the author is the user or the process that wrote it.

## Shape

```
NOTES: <n> checked, <faults> with FAULT, <warn> with WARN only, <ok> clean
FAULT: <note>: <item>; <item>
WARN:  <note>: UNVERIFIED | stale since <date>
```

## Rules

- A WARN is not a failure. It says the note must be checked before anyone relies on it.
- Never mark a note verified here. A check is a separate act, by someone other than the author.
- Sweep view (asked for stale or unverified notes only): keep the WARN lines, list stale first (oldest first, with `stale since <date> (<days> days)`), then
  unverified by date, headed `SWEEP: <n> stale, <m> unverified, of <total> notes`; `SWEEP: none` if empty.
- If the check itself says a field is not a date, report that as a FAULT. Do not guess the date.

## When

Check the provenance header of existing vault notes - generated, verified, sources cited in the text, stale_after date and the what-would-kill-it line - and list each note that is missing a field or has gone stale. Use before relying on a note, before reviewing a vault, or when someone asks "where did this come from" or "can I trust this note". Reads only.
