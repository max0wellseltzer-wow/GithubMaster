---
name: session-brief-check
description: Checks a forward brief has its sections, real read-first paths, a done-when check and fits the size cap. Use before sending a brief, or when another session's brief looks thin. Reads only.
---

# Session brief (check)

A brief that is missing a part sends the new session searching. This checks the brief has every part and that its
paths are real, before anyone hands it over.

## Steps

1. Name the brief file. Check the size is under 8 KB:
   ```bash
   wc -c < "<brief file>"
   ```
2. Check the sections. Each of these headings must appear once (a `##` line):
   ```bash
   for h in "Aim" "Read first" "Task" "Done when" "Do not" "Report back"; do
     n=$(grep -c "^## $h" "<brief file>"); echo "$h: $n"
   done
   ```
   A count of 0 is a missing section; 2 or more is a duplicate.
3. Check the read-first paths exist. List the lines under `## Read first` and test each:
   ```bash
   sed -n '/^## Read first/,/^## /p' "<brief file>" | grep -oE '`[^`]+`' | tr -d '`' | while read -r p; do test -e "$p" && echo "ok $p" || echo "MISSING $p"; done
   ```
4. Read the `Done when` part. It must name a command or a check with an expected result. A wish is a miss.
5. Give the report in this shape:

```
SESSION BRIEF (check)
file:     <brief file>
size:     <bytes>, <under 8 KB | over>
sections: <missing or duplicate, or all present>
paths:    <missing paths, or all present>
done:     <named check, or MISS>
verdict:  READY | FIX <count of misses>
```

## Rules

- Read only. Fix the brief in its file only after the user says so.
- A path in the brief that is only planned, not real, is a miss: say so.

## When

Check a forward brief before it is handed to another session - the required sections are there, the read-first paths exist, the done-when check is named, and it is under the size cap. Use before sending a brief, or when a brief from another session looks thin. Reads only.
