---
name: twin-check-new
description: Checks files a session just made for copies (_v2, _new, old_, same body). Use when a session ends or before a commit with new files, or asked 'did this create a copy'. New pairs only.
---

# Twin check (new)

A twin is the same thing twice: `guard_edit_v2` beside `guard_edit`, or two functions with the same body under
other names. The duplicate check finds them. This version looks only at pairs where one side is new since the last
commit, so a session is not held to account for an old repo's old copies.

## Steps

1. Run the installed copy on the repo. It reads the repo, not GithubMaster:
   ```bash
   python3 -S -B <repo>/.claude/hooks/dupes_check.py
   ```
   Exit 0: no new twin. Exit 1: each pair is printed, one per line.
2. If the copy is not installed (the file is missing), say so and stop. Do not run GithubMaster's copy against
   another repo: it reads GithubMaster's files.
3. For each pair, read both sides. Pick one: merge the new side into the old one, or delete the new side. Keep both only
   when the owner says the twin is deliberate.
4. Report in this shape:
   ```
   TWIN CHECK (new): <count> pair(s) with a new side
   <kind>: <new file or name> beside <old file or name>
   action: merge | delete | owner decides (deliberate twin)
   ```

## Rules

- Never add a line to `config/twins-allowed.txt`: only the owner writes it, and sessions are denied it.
- The check reads function bodies, so it can be right about a copy the names hide. Read the pair before you call it a twin.
- A pair the owner allowed is not a fault. Say so.

## When

Check for twins among the files a session just made - a copy named _v2, _new or old_, two names with the same words, or two functions with the same body. Use at the end of a session or before a commit, when new files appeared, or when someone asks "did this create a copy". Reports only pairs with a new side; old twins are not reopened.
