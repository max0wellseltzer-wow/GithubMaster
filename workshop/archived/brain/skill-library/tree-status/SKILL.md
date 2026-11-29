---
name: tree-status
description: One read-only table for C:\Autotrade and every submodule - branch, commits ahead/behind GitHub, changed files, and whether the root's pointer matches each submodule. Use at session start, before and after landing, before pulling, when Max asks "is everything pushed?", and whenever a push is rejected.
---

# tree-status

Through 2026-10-11..13 the same four questions were asked by hand dozens of times (git status, git log origin/master..,
git submodule status, "is the pointer bumped?") across ten repos. One script answers them together.

## Run
```
python ~/.claude/skills/tree-status/scripts/tree_status.py C:\Autotrade --fetch
```
`--fetch` (about a minute for 11 repos here) makes "behind" true; without it, "behind" reflects the last fetch.
Columns: branch, ahead (unpushed), behind (someone pushed), changed (porcelain lines), pointer (ok / moved / missing).
Then an "Attention" list: what to push, pull, or commit. It never changes anything except `git fetch`.

## First real run (2026-10-13), and what it means
All ten submodules: 0 ahead, 0 behind, pointers ok (tv-screener had 1 changed file). **The root `C:\Autotrade` was 168
commits behind GitHub with 389 changed files.** Other sessions land through their own clones and push; the live root
checkout is not pulled. Do not pull it blindly: a root with hundreds of local changes and live sessions needs
`chain-fork-guard` first (append-only chain files edited on both sides), then a planned pull by the session that holds
the pen, announced on the mailbox.

## Reading the attention list
- *N commit(s) not pushed*: push after the project's full check (`land-a-change`).
- *N upstream commit(s) not here*: fetch/rebase before landing, or land-a-change's `land.py` will cherry-pick onto them.
- *N changed file(s) not committed*: uncommitted or untracked work (the `changed` column); commit, stash or say it is scratch. Until 2026-10-24 the footer said "Nothing to push, pull or commit." over a table of changed files.
- *root pointer differs*: the submodule moved; push the submodule first, then commit the pointer in the root.
- *no upstream / detached HEAD*: a scratch state; say so before anyone lands from it.
Tests: `scripts/test_tree_status.py` (4 tests on real temporary repos with a submodule; 5 of 5 planted bugs caught).
Selftest: `python scripts/tree_status.py --selftest` (hermetic: pure checks + temp repos; PASS/FAIL per check).
