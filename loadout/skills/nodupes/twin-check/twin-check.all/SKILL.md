---
name: twin-check-all
description: "Finds every twin in a repo: _v2, _new, old_ copies, shared-word names, same function bodies. Use before a merge, in an upkeep pass, or when the owner asks for 'every twin'."
---

# Twin check (all)

This version checks every pair in the repo, not only the new ones. Use it where the repo must stay clean, before
merging two repos, or in an upkeep pass. Old twins will show up: that is the point of this version.

## Steps

1. Run the installed copy on the repo with `--all`:
   ```bash
   python3 -S -B <repo>/.claude/hooks/dupes_check.py --all
   ```
   Exit 0: no twin in the repo. Exit 1: every pair is printed.
2. If the copy is not installed, say so and stop. Do not point GithubMaster's copy at another repo.
3. Group the pairs by kind: same name, version of, same words, same body. Count each group.
4. For each group, name the file to keep, and say what the others would become: merged, deleted, or allowed by the owner.
5. Report in this shape:
   ```
   TWIN CHECK (all): <count> pair(s) in <repo>
   same name: <n> | version of: <n> | same words: <n> | same body: <n>
   keep:      <file>, ... (one per pair)
   owner:     <pairs to allow or decide>
   ```

## Rules

- Read only. Never delete or merge a file here: the owner decides which copy stays.
- Do not write to `config/twins-allowed.txt`. Sessions are denied it; the owner adds the line.
- A same-body pair can be two real functions that happen to match. Read both before calling it a copy.

## When

Check the whole repo for twins - every pair of files or names that are versions of each other (_v2, _new, old_), share their words, or hold the same function body. Use for a repo that must stay clean, before a merge, in an upkeep pass, or when Max or the owner asks for every twin. Reports all pairs, old ones included.
