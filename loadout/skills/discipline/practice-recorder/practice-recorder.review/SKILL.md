---
name: practice-recorder-review
description: Checks the owner's practice table rows and lists the rules that apply now. Use before work the table might govern, or asked 'what are my rules here'. Reads only.
---

# Practice recorder (review)

A rule the owner gave is only useful if a session can find it and trust it. This reads the table, checks its
rows, and lists the ones that touch the current task.

## Steps

1. Find the table: `loadout/practices/README.md` in the repo.
2. Check its shape:
   `python3 -B {{GHM}}/loadout/skills/discipline/practice-recorder/practice_rows.py check <README>`
   Show the output. Any line it names is a broken row.
3. List the rows. Use `grep -n "^| " <README>` and skip the header.
4. For the current task, pick the rows whose `About` matches the work (for example "Tests" for a test change).
5. Report in the shape below. Quote the owner's words exactly, from the row.

## Shape

```
ROWS: <n> checked, <faults> faults
APPLIES: <About> - "<owner's words>" (<date>)
         <About> - "<owner's words>" (<date>)
NOT RE-READ BY OWNER: <n> rows marked with the dagger sign
```

## Rules

- Quote the words, never paraphrase a row.
- A row marked with the dagger sign was copied from another note. Say so.
- If no row applies, write `APPLIES: none` and go on.
- Do not change the table here.

## When

Read the owner's practice table and check each row - a quote, an ISO date, a note of whether the owner has re-read it - and list which rules apply to the current task. Use before starting work the table might govern, or when someone asks "what are my rules here". Reads only; changes nothing.
