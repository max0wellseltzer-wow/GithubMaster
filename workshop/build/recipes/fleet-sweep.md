# Recipe: sweep many sessions' pull requests at once (census, update stale PRs, fold helper branches)

**Use it:** many sessions or helpers have open pull requests or branches; "which sessions are basically done", stale PRs, duplicate PRs, a wave of helper branches to fold into one PR.
**Why:** on 2026-12-15 one session brought 13 stale PRs up to date and folded 104 fixes from 16 helper branches into
one PR. Three things went wrong by hand and are now caught by a tool: two branches each deleting a different copy of
a duplicate import merged cleanly into a file with neither (NameError); a `.pyc` in a template folder crashed the
project start; append-only logs (`surface/cases.txt`, `config/renames.txt`) conflicted on every merge.

## Steps

1. Census: `ghm fleet census OWNER/REPO`. One line per open PR (`DONE`, `ONE MORE PASS`, `LIVE`, `STALE`) and a
   scoreboard with what moved since the last census. LIVE ones belong to a running session: leave them.
2. STALE and ONE MORE PASS: merge master in (`recipes/merge-master-in.md`; skill `fleet/stale-branch-update`).
   Duplicates of a merged PR: close with a comment (skill `fleet/duplicate-pr-sweep`).
3. A wave of helper branches: mine the tasks first (skill `fleet/task-mine`, `premise-check` on each), run them
   (`wave-run`), then fold: `git merge` each branch into one integration branch.
4. Before pushing the fold: `ghm fleet collisions <base> <branch>...`. It runs the selftest of every file 2+ branches
   touched and compares hook copies with their `.claude/hooks/` twins. A clean git merge is not a working file.
5. `ghm fleet leaks` (checkup's `leaks` check runs it too), then `python -B workshop/bench/verifyGHM.py`: VERIFY OK.
6. A step refused by a guard or auto mode: hand it to Max in one line (skill `fleet/blocked-action-handoff`); never
   work around it.

The whole sweep as a flow: `loadout/skills/flow/flow-blocks/flows/fleet-sweep.flow`; a wave: `fleet-wave.flow`.

## Real example

PR 389 (2026-12-15): wave 1 (44 tasks) and wave 2 (60) on 16 helper branches, folded with `git merge`, then master
merged in; VERIFY OK on the combined tree. The import-collision NameError in `guide.learn` is the fixture in
`fleetGHM.py --selftest`.
