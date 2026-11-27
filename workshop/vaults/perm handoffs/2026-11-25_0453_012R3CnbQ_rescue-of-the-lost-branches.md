# Handoff: the lost branches rescued into master, and the doubled hooks (2026-11-25, cloud session 012R3CnbQ)

Written in the vault on Max's word ("save it"). He typed `/handoff`, which is not installed in cloud sessions,
so this note was written by hand. It points to where things are; the files and the pull requests hold the
state.

## Start here

1. Start from `master`. Everything this session did is merged: pull requests 16, 21 and 22 on
   `max0wellseltzer-wow/GithubMaster`. `git log --merges --oneline -4 3c365e7` shows them.
2. The branch `claude/zealous-einstein-kkyzzh` is this session's. Its pull requests are merged, so a new
   piece of work restarts it from `master`.
3. Other sessions merge into `master` all the time. Fetch it again right before any merge.

## Done

- Windows:
  - the five `.githooks/` files are stored as executable (`100755`);
  - `loop.cycle`'s selftest writes as Claude Code does (`newline=""`), so it passes on Windows;
  - the gate prints every `FAILED` line, even one above its 30-line tail. Before this fix, the failing piece
    was hidden.
- `bench`: it leaves no `__pycache__` (`sys.dont_write_bytecode`). The root `.gitignore` holds `__pycache__/`.
- Pull request 21 merged every open line of work, each branch whole, so GitHub marked its pull request merged
  too: 5, 8, 9, 11, 12, 13 and 14. The table in pull request 21 says what each brought and how each conflict
  was settled. Pull request 4 was closed: `master` already passes preset arguments.
- GithubMaster's own hooks each run once. `rtk_guard`, `graph_fresh`, `fractal` and `cache_keep` had been
  running twice, once from `loadout/` and once from the `.claude/hooks/` copy lean-long added (aff53f3).
- Pull request 22: `settings_merge.merge()` now identifies a hook by its script's name, flags and matcher,
  whatever folder it is in. A hook that already runs where it lives (`$CLAUDE_PROJECT_DIR/<not .claude/hooks>`)
  keeps its copy's hook out. Proof: lean-long applied to a fresh copy of GithubMaster doubles those four with
  the old code and none with the new one.
- `bench --meter` lists an async hook as "async, not timed". Before, it timed `idle_handoff --wait` at 20 s.
- `checkupGHM`: 12 faults when this session began. It and another session fixed the same ones in parallel
  (`focus` known, ledger.record denies hand edits of its append-only file, `changed_tests.py` and
  `forced_rules.py` in `PROJECT` with why, the "Built so far" table whole); master's wording was kept.
  On 2026-11-27 two are left: `.git/hooks/` (holds on the PC's checkout) and a table in `22-the-x-stacks.md`
  with no `|---|` line, on a page two sessions were still editing.

## Open, and whose

1. `claude/sweet-curie-sd28vd` ("the great loadout"). Its own session (session_012R3CnbfhEf…) is landing it as
   pull request 18. At 04:48 UTC that merge was refused by the duplicates gate and the session was working on
   it. Leave it to that session. If it stops without landing, merge the branch onto `master`:
   - keep master's `loadout/kits/rtk/rtk.base/rtk_guard.py`;
   - keep both sides' rows in `usage.txt` and `exams.txt`;
   - run `bench --map`, the gate, and a `checkupGHM` compare against master.
2. `workshop/bench/STACKS.md`: Max's, on the PC. Run `python workshop/bench/benchGHM.py --stacks` from
   `C:\GithubMaster` (not `C:\Users\Max`), then add, commit and push.
3. `brain`, branch `skill-library-full`: looked at, and nothing to fix.
   - `brain/library/catalog.jsonl` (54 MB) has been on `main` since ce24ef45. GitHub warns above 50 MB and
     refuses above 100 MB.
   - `skill-library/skill-maestro/state/listing/Max_settings.json.*.bak` holds settings only: no key, token or
     password, by name or by shape.

## Traps

- The dupes gate refuses two functions with one name, even when they do different jobs. Rename one;
  `config/twins-allowed.txt` is Max's.
- `island_check --strict` refuses a second build of an idea master has. That is Max's decision, not a
  session's.
- An `install.py` with no `--selftest` takes `--selftest` as a repo path and installs into a folder of that
  name.
- A hook script with no selftest waits on stdin forever. Run it with `</dev/null` and a timeout.
- Python run without `-B` (or importing a piece from a one-off script) leaves `__pycache__`, and the checkup
  counts it as a fault.
