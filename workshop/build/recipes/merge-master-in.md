# Recipe: bring master into a branch whose pull request conflicts

**Use it:** GitHub says a pull request has conflicts, or a merge organizer puts it in a train behind others.
**Why:** most conflicts here are in generated pages, where both sides are out of date anyway. Hand-editing them
makes a page no run ever wrote. The rest are two sessions adding rows or tests at the same spot, and both should stay.

## Steps

1. `git fetch origin master && git merge --no-edit FETCH_HEAD`. Merge only: no rebase and no force-push on a branch
   that has a pull request (someone may have pulled it).
2. Generated pages: take either side, then let their writer rewrite them:

   | Page | Its writer |
   |---|---|
   | `workshop/maps/PIECES.md`, `workshop/vaults/pieces/pieces.canvas` | `python -B workshop/bench/benchGHM.py --map` |
   | `workshop/bench/STACKS.md` | `python -B workshop/bench/benchGHM.py --stacks --only <stack>...` (only the rows this branch touched) |

3. Hand-written files (tables, selftests, command lists): keep both sides' lines. Fix any count both changed
   (for example "15 ways of working" becomes 16).
4. `python -S -B loadout/checks/gate/gate.base/check_gate.py --run` and `python -B workshop/bench/checkupGHM.py`.
   Checkup's `proof` check catches a STACKS.md row that is missing a piece its stack file now lists.
5. Commit the merge, push, and say in the pull request what was taken from where.

## Real example

Pull request 145 (the `craft` stack) behind master's ramble-forge: one conflict, in `workshop/build/README.md`'s
table. Both rows were kept and the recipe count went to 16. Then GATE OK, checkup 0 faults, and every stack re-proved.
