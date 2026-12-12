---
name: merge-cloud-branch
description: How to evaluate and land (or hand back) a branch written by a cloud Claude session. Use when mailbox "#41" or a branch list shows unlanded cloud work, before merging anything from origin/claude/*.
---

# merge-cloud-branch

1. **Fetch and count:** `git fetch`, then `git log --oneline origin/master..origin/<branch>` and
   `git diff --stat origin/master...origin/<branch>`. Use `origin/master`, not a local `main` (this repo's default is `master`).
2. **Is it already landed?** `git merge-base --is-ancestor origin/<branch> HEAD`, and `git cherry HEAD origin/<branch>` (lines
   starting with `+` are not in master).
3. **Trial merge without touching the tree:** `git merge-tree --write-tree --name-only HEAD origin/<branch>`. Count the CONFLICT
   lines. Add/add conflicts mean both sides built the same thing.
4. **Decide:**
   - Additive and no conflicts: land the files (`git show origin/<branch>:path > path` - not `git checkout`, the guard blocks it),
     run its tests and a verification on real data, commit.
   - Conflicts in files another session owns, or more than ~1,000 changed lines: do NOT hand-merge. Post on mailbox #41 asking
     the cloud author to rebase, with the rules attached (fee 0.80%, no Kraken, do not touch files owned by others, register tests).
5. **Read what a branch turns on by default** before landing (data-pools turns Bybit on, which refuses US users).
6. **Copy the lesson, not the number:** cloud claims about outside sites are unverified unless a receipt shows a page was read.
7. **Windows first (2026-10-13):** cloud code has only ever run on Linux. Run the windows-port-audit scanner on the
   branch (`--diff origin/main`) before the full check, then the project's check on THIS PC. tv-lens/tv-forge
   (E22, E68, E69) and tv-blend (E5, E6) had Windows-only failures that the branch's green CI never saw; wave 3's
   first Windows check was red too (3 failed), cause not recorded here.
8. **Decision rows:** if the branch adds DECISIONS.md rows, follow the decision-renumber skill. Main's numbers win.
   A moved row gets `(was Dnn on <branch>)`, and `check_decisions.py --base origin/main` must say OK.
9. **The root repo's default branch is `main`** (the `origin/master` lines above hold for the tv-* project repos).

## The tool (ships with this skill)
```python
from branch_triage import decide
t = decide(left_right=out_of("git rev-list --left-right --count origin/master...origin/<branch>"),
           cherry=out_of("git cherry HEAD origin/<branch>"),
           merge_tree=out_of("git merge-tree --write-tree --name-only HEAD origin/<branch>"),
           numstat=out_of("git diff --numstat origin/master...origin/<branch>"),
           name_status=out_of("git diff --name-status origin/master...origin/<branch>"),
           owned_by_others=["screener/live.py"])
print(t["verdict"], t["reasons"], t["reminders"])
```
`python branch_triage.py --selftest`. It parses the text of the read-only commands above (it never runs git) and applies
step 4: ALREADY LANDED, LAND (additive, clean, <= 1,000 lines), HAND BACK (conflict in another session's file or too big),
or REVIEW, counting add/add conflicts and reminding about windows-port-audit and decision-renumber when DECISIONS.md moves.

## See also (batches, pastes, partial landings) - added 2026-10-16
- landing-inbox: many branches in one pass (census + per-branch policy before merging); landing-inbox: check pasted packets' branch@sha / scope / DO-NOT-LAND claims against git now.
- branch-file-copy: step 4's "land the files" as one tested command (byte-identical, refuses to overwrite); branch-followup-scan: the branch's own unfinished follow-ups.
