---
name: branch-integrate-collisions
description: Finds silent breaks git did not flag after merging branches, by running touched selftests. Use when asked to "check the merge", after branch-integrate, or when a merged tree fails a test no branch failed.
---

# Collisions: clean merges that broke

Git merges hunks, not meaning. On 2026-12-15 one helper removed the first of two identical `import settings_merge`
lines and another removed the second. Both merges were clean; the merged file had no import at all, and the
gate failed with `NameError: name 'settings_merge' is not defined`.

## Find the files at risk

```
for b in <branches>; do git diff --name-only <base>...$b; done | sort | uniq -d
```

Every file listed was changed by two or more branches.

## Check each

1. Run its own test or selftest (`python -B <file> --selftest`, or the test that covers it).
2. Compare with each branch's version: `git diff <branch> -- <file>`. If both branches made the same fix two ways,
   keep one branch's whole file: `git checkout <branch> -- <file>`.
3. An installed copy of the file (`.claude/hooks/<name>`): `cmp` it with the piece; copy if they differ.

## Signs to look for

- duplicate-import cleanups, unused-name cleanups, renames of a shadowed function: two helpers love these;
- the same test case added twice under two names;
- a counter or list both branches incremented (counts in docs, `N cases`).

Report each file: which branches touched it, the check you ran, and what you kept.

## When

After merging several branches, find the silent breaks git did not flag - two branches that each removed a different copy of a duplicated line (now both gone), two fixes of one bug stacked, an installed copy left behind - by running the selftest of every file two or more branches touched. Use right after branch-integrate, before the full check, or when a merged tree fails a test no single branch failed.
