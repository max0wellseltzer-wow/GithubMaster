# Handoff: the craft stack, plan/move/near, and the merge train (pull request 145)

## Goal in Max's words
"use the following transcript to do 12 fascinating-useful-conceptual-innovative-purposeful-relevant-sublime
things-code-tools-ect for githubmaster", then "a workflow for creating workflows", then "Finish everything,
literally all of it", then "get literally everything done we need so merging improves githubmaster instead of harms it".

## Read first
1. Pull request 145's description (branch `claude/laughing-archimedes-xtvgrt`).
2. `workshop/build/recipes/source-to-stack.md` and `merge-master-in.md`.
3. `python -B workshop/build/makeGHM.py steps move`.

## Where the work stands
- 12 pieces and `loadout/stacks/craft.txt`: built, selftested, stack proven (measured: 0 bytes at start).
- `lookGHM.py near`, `makeGHM.py plan`, `makeGHM.py move`, `benchGHM.py --stacks <name>|a,b|changed`: built, selftested.
- `move --make` on the real tree: not checked. A clone and a worktree to try it in were both refused here; only
  its selftest (temp git repo) proves it.
- Cloud setup fault (memory.clock's selftest commit needed a signer): fixed and proven with a no-signer git config.
  Not checked in a fresh container.
- Checkup's `proof` now catches a STACKS.md row missing a piece its stack file lists (seen: it caught a removed piece).

## Open gates
- The pull request is a draft, slot 8 in the merge organizer's train (session 012R3CnapH9J6fqbnn2XGVun). Its rule:
  when it says #162 and #158 are in, merge master in, rewrite the generated pages, push, reply "145 final <sha>".
- #145 and #146 conflict in `workshop/build/makeGHM.py` (both add a selftest block and change the OK line) and
  `workshop/build/README.md`. Keep both sides. The organizer was not told: its session needs a trusted device.

## Only Max can do
- Merge or not. Whether the `craft` row stays in the main README's stack table now.

## Traps
- `benchGHM.py --map` does not write STACKS.md; `--stacks changed` does, in seconds.
- A relative path after `cd $VAR` is refused by the layout guard. Clones, worktrees and preset applies on the
  live checkout were refused by the permission classifier: do not retry them.
