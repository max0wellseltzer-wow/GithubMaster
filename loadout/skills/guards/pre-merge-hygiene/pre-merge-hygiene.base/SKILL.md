---
name: pre-merge-hygiene
description: Lists stashes, stray branches, extra worktrees and uncommitted files that make a merge unsafe. Use before a merge or repo move, or asked 'is it safe to merge these'. Reads only.
---

# Pre-merge hygiene

A merge that reads only commits misses work that lives outside them: a stash, a branch with commits the main
line lacks, a second worktree, a file changed but not committed. This check lists those for each repo before
anything is merged. It is the same list the merge planner refuses on.

## Steps

1. Run the check on each repo that will be merged, the one kept and the one archived:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/guards/pre-merge-hygiene/hygiene.py <repo> [<repo> ...]
   ```
2. Read each block: a line per held item, or `clean`. Exit 1 when any repo holds work.
3. For each held item, say what the owner must do with it, and do not do it: commit or discard the change,
   push or drop the branch, pop or drop the stash, remove the worktree. Those are his decisions.
4. Report in this shape:
   ```
   PRE-MERGE HYGIENE: <count> repo(s), <held> held item(s)
   <repo>: clean | <kind> <item>, ...
   before merging: fix the held items above | safe to plan the merge
   ```

## Rules

- Read only. Never run `git stash drop`, `git branch -D`, `git worktree remove` or a commit from here.
- A repo that is not a git repo cannot be merged from its commits. Say so.
- After the owner fixes items, run the check again before the merge.

## When

Before merging or moving repos, list the stashes, stray branches with commits the current one lacks, extra worktrees and uncommitted files that would make a merge unsafe. Use before a merge, a repo move, or when someone asks "is it safe to merge these". Reads git state only; changes nothing.
