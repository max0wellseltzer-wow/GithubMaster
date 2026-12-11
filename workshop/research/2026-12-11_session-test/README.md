# 2026-12-11: testing what the 2026-12-09/10 session built, then fixing it

What was tested:
- #291: graph-first map, frugal stack, `ghm brief`
- #292: review fixes
- #293: everywhere on frugal, shell-aware cd line
- #294: obsidian.inbox

Fixes landed in #299 and in brain#58, then in the exam-path commit (ef41ecaf).

## Scorecard (before the fixes)

| # | Item | Result | Proof |
|---|---|---|---|
| 1 | Bench | pass | checkup `35 checks, 0 faults`; surface `SURFACE HOLDS: 31`; selftests of graph_map, obsidian_inbox, everywhereGHM and steps_line OK |
| 2 | Graph-first, 5 questions | 4 right, 0 wrong, 1 missed | `def`/`callers`/`outline` were right and rg agreed. `query "where is the ghm brief command implemented" --budget 600` missed `loadout/ghmGHM.py:833`: Python module constants (`BRIEF`) are not graph nodes |
| 3 | obsidian.inbox | pass | Stop, then 2 notes edited, then SessionStart gave `notes/books.md (0 min ago): names TallyBook src/ledger.py:5` and the second note, each with its symbol's file:line |
| 4 | everywhere | 2 fails | An owner's `.claude/hooks/guard.py` was stripped for its name. Two `on` in one second overwrote the backup. on/status/off kept the owner's hooks |
| 5 | frugal vs lean at start | frugal holds | 1,731 bytes at start, 0 hooks per shell command. The lean row was stale (5 shell hooks, not 4) |
| 6 | frugal vs sure-quality exam | see below | |

Known bugs, all confirmed:
- `ghm update` on Windows: os error 32.
- `ghm apply` stopped at 1800 s on a big repo while graphify kept running.
- everywhere stripped an owner hook that shares a name with a loadout script.
- brain's `.graphifyignore` and `preset.txt`. The cloud graph was 247,434 nodes, of which 205,597 came from skill-library and harnesses (234 MB, 189 s build).

## Fixes

| # | Fix | Where |
|---|---|---|
| 1 | brain `.graphifyignore` leaves out skill-library/ and harnesses/: 247,434 → 13,209 nodes | brain#58 |
| 2 | brain `.claude/preset.txt`: frugal | brain#58 |
| 3 | STACKS.md lean and frugal rows measured again | #299 |
| 4 | everywhere `on`: backups are created, never written over; none when the parsed settings are unchanged | #299 |
| 5 | frugal preset gains obsidian.inbox | #299 |
| 6 | `strip_old` judges a hook by its script's text (same, CRLF or older version), not its name | #299 |
| 7 | apply stops a timed-out installer's whole process group; graphify.base waits at most 300 s for the first graph; graph_fresh keeps a shrink caused by a `.graphifyignore` change | #299 |
| 8 | `ghm update` on Windows hands the package update to `update.cmd` in a new window after ghm closes | #299 (not run on Windows) |
| 9 | Two graphify patches for upstream | `../2026-12-11_graphify-upstream/` |

## Why the exam broke, and what fixed it

- **First frugal run, 0/6.** The exam copy's own commit, which deletes the hidden files, reads to breath.ladder as
  thousands of unmerged lines. That is past its hard line, so every write was held. Fix: exam sessions get
  `GHM_SAVE=off` (benchGHM).
- **sure-quality never finished.** It took 2 h for 5 of 6 turns, against 325 s for frugal.
  - Its Stop check runs every selftest (about 110 s), and two of them failed in the copy, so each turn was sent
    back 8 times: 1,009 s of Stop hooks in one turn, from 108 runs.
  - save_ladder's selftest failed whenever `GHM_SAVE` was set in the shell. It now runs with it unset.
  - fractal.bench's selftest called q09 stale, because the exam's arms delete `.claude/`. A file git still holds
    but the copy took away no longer counts as stale.

## Exam: frugal vs sure-quality, hard2 (6 changes to one check), haiku, 5 runs each

Rows: `workshop/bench/exams.txt` (2026-12-11, `/home/user/ghm-fix`). Valid runs only: the 03:07 frugal 0/6 was the
save-ladder hold above, and the first two sure-quality tries never finished.

| Arm | Runs | Right | Tokens per run | Seconds per run | Cost per run |
|---|---|---|---|---|---|
| frugal | 5 | 5 of 5 (6/6 each) | 1.69M - 1.91M (mean 1.82M) | 257 - 1050 (mean 630) | $0.05 - $0.06 |
| sure-quality | 3 | 3 of 3 (6/6 each) | 2.73M - 5.40M (mean 3.76M) | 1768 - 2989 (mean 2376) | $0.09 - $0.17 |

- **Same grade, about 2x the tokens and 4x the time.** On this task sure-quality's extra checks caught nothing frugal missed.
- **Where the time goes.** sure-quality's Stop pieces send most turns back once or twice: lift.decider (no
  `Falsifier:` line), review.diff, and claims.tests (from the kept transcripts in `/tmp/exam-transcripts`). Each
  send-back costs another turn, plus a full selftest run (about 110 s). It no longer loops 8 times: the fixes above hold.
- **frugal's slow runs (992 s, 1050 s).** The session ran `verifyGHM.py` in the copy, where it cannot pass (the copy
  has no hidden files). That is time spent, not a wrong answer.
- Runs 4 and 5 of sure-quality were cut short twice by worker restarts. They are added below when they finish.

## Two more fixes the exam needed

- **A worktree copy lost `core.hooksPath`.** benchGHM re-inits git in a copy made from a worktree, so the copy's own
  gate failed `git config --get core.hooksPath`. The copy now takes the repo's value.
- **fractal.bench, second fix.** The exam commits "the preset" after it deletes `.claude/`, so git no longer lists the
  file as deleted. An answer under a `.claude/<sub>/` folder that is gone whole now counts as taken away too.
