# The headroom task

Ticket 19 asks for a sheet that bare gets right about 3 times in 10, scored by how many of its checks pass.
This folder is the first candidate. **It is not there yet: bare haiku is right 6 times in 10, bare sonnet 3 in 3.**
The score by checks does spread on haiku (1/6 to 6/6), so a loss can show there; a lift has little room.

## What is here

| File | What it is |
|---|---|
| `headroom-exam.toml` | the sheet: one session, six changes to `loadout/usageGHM.py`, one a turn |
| `hidden_test_headroom.py` | the hidden grade: part 1 to 6, one part a check, put into the copy after the session ends |
| `reference/headroom.patch` | the reference solution, kept the way `--refs` and `--keep` expect |

## Prove the grade (no session, a few seconds)

Run from the repo's root:

    python -B workshop/bench/benchGHM.py --refs workshop/vaults/wayfinder/first-whole-preset/headroom-task/headroom-exam.toml
    python -B workshop/bench/benchGHM.py --exam . --questions workshop/vaults/wayfinder/first-whole-preset/headroom-task/headroom-exam.toml --keep

Run on 2026-11-27: the first says "the grade fails as committed and passes with its reference", the second
"KEEP OK (headroom-exam.toml: 0 faults)".

## Run it (a paid session)

    python -B workshop/bench/benchGHM.py --exam . --questions workshop/vaults/wayfinder/first-whole-preset/headroom-task/headroom-exam.toml --model haiku --arm bare

Each usage row carries `checks` (such as `4/6`). RIGHT only at 6/6.

## What bare scored (2026-11-27, all sittings run by the session that built this)

The sheet as committed (`headroom-exam.toml d0d6ea331103` in `workshop/bench/usage.txt`):

| Model | Sittings | RIGHT | Checks passed, each sitting | A sitting took | A sitting cost |
|---|---|---|---|---|---|
| haiku | 10 | 6 | 2, 6, 3, 1, 6, 6, 6, 3, 6, 6 (45 of 60) | 935 to 1,858 s | $0.24 to $0.39 |
| sonnet | 3 | 3 after the regrade below (2 as recorded) | 5, 6, 6 as recorded | 448 to 687 s | $1.48 to $1.95 |

One check was taken out of the grade after the first sonnet sitting: it swapped `cold_calls` for a stub to see
whether `session_row` had a rule of its own, and failed a copy that did keep the rule in one place (in a helper
that `cold_calls` wraps). With it gone that sitting's copy passes 6/6; its row in `usage.txt` still says 5/6.
The five haiku copies of that round were graded again with it gone: no score changed.

What the four haiku sittings that were not RIGHT got wrong:
- three broke `--cold` (change 1) while adding `--json` (change 5): two made `--cold` refuse to run without
  `--json`, one changed the order of its lines. Parts 1, 2 and 5 all read `--cold`, so one break costs three checks.
- one printed the `--cold` line in a form of its own from the start.
- one also crashed `cost_of` on a model name that is not a string, and one never read each transcript once.

An earlier form of the sheet (`headroom-exam.toml d4e993eb9037`, without the rules on junk counts, exact money
and reading each transcript once): sonnet 3 of 3 RIGHT; haiku 4 sittings, 6/6, 6/6, 1/6, 2/6, but that grade
leaned on `rows_for`, which no ask named, so its two low scores are not fair ones.

## What this says about the next candidate

- Changes with a clear rule, one a turn, in one file: sonnet passes them every time, also with exact-money and
  junk-input rules. More rules of that kind are not likely to bring sonnet down.
- What did cost haiku checks was a later change breaking an earlier one. A sheet with more such crossings, or
  with asks that leave the rule to be found in the repo, is the thing to try next. That is a guess, not a result.
