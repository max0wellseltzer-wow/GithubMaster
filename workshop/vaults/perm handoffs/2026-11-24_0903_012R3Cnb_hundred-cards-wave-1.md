# Handoff: the hundred cards and wave 1 (2026-11-24, cloud session 012R3Cnb)

Written in the vault on Max's word ("yes write the handoff note"). It points; the files hold the state.

## Start here

1. Pull request 10 on `max0wellseltzer-wow/GithubMaster` was merged into `master` on 2026-11-24 (merge commit
   `fdd4c4c`): start from `master`. It carried the first 52 commits of `claude/wizardly-gates-l99u1d` (draft
   pull request 7). That pull request is still open: another session went on pushing to it (8 commits `master`
   lacks at 09:06 UTC: bench rows of the clean round, ticket 18's 77 sources), and it now conflicts with `master`
   in `usage.txt`, `exams.txt` and `TESTS.md`. To land it: merge `master` into it, keep both sides' rows, keep
   `TESTS.md`'s new lines and the word "until" on `[next]`, run the keeper, merge. `git log 9ea5d10..76c9208` is
   this session, commit by commit.
2. Read `workshop/vaults/wayfinder/first-whole-preset/19-the-hundred-cards.md`: the 100 cards, the waves, the
   table "Built so far", the list "Wave 1 still owed". That page is the whole state. Ticket 18 is the assignment.
3. Work in a worktree (`.claude/worktrees/<name>`); the main folder refuses edits. The cloud container is gone
   after the session: only what is pushed remains.

## Built (each: selftest passes, dupes and island checks pass, stacks alone, listed in PIECES.md)

| Card | What | Where | Its result |
|---|---|---|---|
| 1 | `ledger.record` | `loadout/kits/ledger/ledger.record/` | 100 of 100 rows from two writers at once; took the 128 bench rows |
| 12, 2, 3 | `budget.bill` | `loadout/kits/budget/budget.bill/` | one transcript reader; no dollars unless prices are given (a fit from bench rows was off by up to 28%) |
| 52 | `memory.indra` | `loadout/kits/memory/memory.indra/` | 11 planted faults fail; found one line of `TESTS.md` out of form (put right) |
| 20 | `cache.lint` | `loadout/kits/cache/cache.lint/` | no start hook here changes within a second; RTK's start line is a slow counter, seen only by the compare-with-last-run |
| 86 | the grade keeper | `benchGHM.py --exam <repo> --questions <sheet> --keep` | wide task: KEEP OK in 11 seconds, no session. Reference: `read-task/wide-four.reference.patch` |
| 74 | `packet.handbrief` | `loadout/kits/packet/packet.handbrief/` | goes on `packet.state`, adds one settings value. No bench row: not proven |
| 34 | `index.count` | `loadout/kits/index/index.count/` | real counts work; the estimate's kill test fired (worst miss 30.45% on 40 files), so it refuses |

No piece has a `--rent` verdict. Six change no session. `packet.handbrief` does, and needs the resume task,
three runs a side.

## Owed, in order

1. The long fable task. `exam()` needs follow-up asks into the same session first (ticket 19 says how).
2. A task bare gets right about 3 times in 10, scored by checks passed (`exam()` records only RIGHT or WRONG).
3. A way for the keeper to use one patch for two questions (`wide-resume` shares `wide-four`'s grade).
4. `packet.handbrief`'s resume runs. Then wave 2 (13 cards), each wave proven or cut before the next.
5. The full bench (about 9 minutes) was not run: new pieces read "not benched yet" in PIECES.md.

## Max's words this session, verbatim

- "yes to all 3, keep building wave 1". The three: the layer contract (a role a stack fills once, one file it
  publishes at `.claude/layers/<role>.json`; first one is price, `budget.meter`); `skills.scoped` as the reading
  of the five Cursor rule files he attached; long fable screenings started once the long task is written.
- "yes write the handoff note"

## Traps this session paid for

- The brief was not in the checkout it was named in: it was on another branch. Look on the remote branches.
- A reference patch stops applying when anyone edits beside the spot it changes. The keeper says so; make a
  new one with one bare run (this one: sonnet, RIGHT, $0.33, label `wide-exam.toml reference-run` in usage.txt).
- Adding a line to a sheet changes its label, and rows are pooled by label. The keeper finds a reference by
  file name for that reason.
- A piece that takes another piece's hook away is refused by the bench ("drops"). Add on top instead.
- `trim.pointer` cuts long command output and writes `scratch/out/` wherever the command ran. Read files with
  the Read tool. `scratch/` and `graphify-out/` are in this clone's `.git/info/exclude`, not in the repo.
- Auto mode refused an `rm -r` of a stray scratch folder. Leave such files; they die with the container.
- Fault not fixed, Max's to fix: `.claude/settings.json` SessionStart hook 4 names
  `C:/GithubMaster/loadout/doctorGHM.py`, so the doctor fails at every cloud start.
- This session ran to 86 requests and 20.8 million cache-read tokens (`budget.bill` on its own transcript).
  Start the tasks in a fresh session.
