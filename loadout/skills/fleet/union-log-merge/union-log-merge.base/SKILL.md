---
name: union-log-merge
description: "Resolves conflicts in append-only files by keeping both sides in order. Use when both branches added entries at one place in a log-like file: PROOF.md, renames.txt, cases.txt, changelogs."
---

# Union merge for logs

Two sessions each add a round at the top of the same log, and git sees one conflict. Neither side is wrong:
keep both.

## Is it a log?

Yes when each side only ADDED whole entries (rounds, rows, list lines) and changed nothing that was there:

```
git diff <base>...<branch> -- FILE | grep '^-[^-]' | head      # no removed lines on either side: a log
```

If a side removed or edited existing lines, it is not a union: resolve it by hand.

## Resolve

1. Find the markers: `grep -n '^<<<<<<<\|^=======$\|^>>>>>>>' FILE`.
2. Delete only those lines, by number, highest first, e.g. `sed -i '77d;49d;8d' FILE`, or with the editor tool.
   Do not delete every `=======` in the file by pattern: a markdown underline can be one.
3. Order: newest first if the file is newest first; for numbered rows (cases 33-34 and 35-44) the numbers decide.
4. Check: no markers left (`grep -c` gives 0), no entry twice (`sort FILE | uniq -d` for one-line rows), the file's own
   check passes (for surface cases: the surface proof; for a rename list: the repo's checkup).

## Generated companions

If a snapshot records the file (a `contract` output case that prints CONTRACT.md), re-record that snapshot after
the union, or the next check fails on a change that is right.

## When

Resolve a merge conflict in an append-only file (proof rounds, changelogs, rename lists, test case tables, index rows) by keeping both sides in order and dropping only the markers, then check nothing was duplicated or reordered wrongly. Use when both branches added entries at the same place in a log-like file, such as PROOF.md, renames.txt or cases.txt.
