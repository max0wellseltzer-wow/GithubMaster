# The headroom task

Ticket 19 asks for a sheet that bare gets right about 3 times in 10, scored by how many of its checks pass.
This folder holds two sheets. Neither is at 3 in 10; on haiku they sit on either side of it:

| Sheet | Bare haiku RIGHT | Bare sonnet RIGHT |
|---|---|---|
| `headroom-exam.toml`, six changes | 6 of 10 | 3 of 3 |
| `headroom-deep-exam.toml`, twelve changes | 1 of 10 | 5 of 5 |

**For haiku there is headroom on both, and the score by checks spreads (1/6 to 6/6, and 4/12 to 12/12). For sonnet
there is none on either: it passed every fair check of the twelve, five times in five.** Numbers and dates are below.

## What is here

| File | What it is |
|---|---|
| `headroom-exam.toml` | the sheet: one session, six changes to `loadout/usageGHM.py`, one a turn |
| `hidden_test_headroom.py` | the hidden grade: part 1 to 6, one part a check, put into the copy after the session ends |
| `reference/headroom.patch` | the reference solution, kept the way `--refs` and `--keep` expect |
| `headroom-deep-exam.toml` | the deeper sheet: one session, twelve changes, one a turn. Turns 1 to 6 are the first sheet's; 7 to 12 cross them (`--tz`, prices by date, `--min-cost` and `--sort`, cache rates by date, `--csv`, `--top` and `--week-start`) |
| `hidden_test_deep.py` | its hidden grade for parts 7 to 12 (parts 1 to 6 are `hidden_test_headroom.py`'s) |
| `reference/deep.patch` | its reference solution, all twelve changes (`--refs` finds a patch by the question's id, `deep`) |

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

## The deeper sheet: what bare scored (2026-11-28, all sittings run by the session that built it)

Proven the same two ways on 2026-11-28: `--refs` says "the grade fails as committed and passes with its reference",
`--exam . --questions <the sheet> --keep` says "KEEP OK (headroom-deep-exam.toml: 0 faults)".

| Sheet's label in `usage.txt` | Model | Sittings | RIGHT | Checks passed, each sitting | A sitting took | A sitting cost |
|---|---|---|---|---|---|---|
| `headroom-deep-exam.toml 8237ba88eea8` (twelve changes) | haiku | 10 | 1 | 4, 4, 11, 11, 4, 8, 12, 4, 10, 10 (78 of 120) | 1,972 to 4,036 s | $0.39 to $0.71 |
| the same | sonnet | 5 | 5 | 12, 12, 12, 12, 12 | 598 to 988 s | $1.92 to $3.41 |
| `headroom-deep-exam.toml a502daaa5217` (its first form, nine changes) | sonnet | 3 | 2 | 9, 7, 9 | 494 to 611 s | $1.70 to $2.01 |

What haiku lost, read in the kept copies:
- four sittings scored 4/12 the same way: `--cold` was no longer a flag at the end (three copies have no `--cold`
  argument left in the file). Eight parts run `--cold`, so that one loss costs eight checks.
- part 7 failed in eight of the ten: among them, three copies changed what the table shows without `--tz` (turn 7 says
  nothing changes without it).
- one copy had no `PRICES` left (part 4), one changed the order of the `--cold` lines (parts 5 and 11).
- one printed the tokens of a `--cold` line in full (`50000`, not `50k`): parts 1, 2 and 12.

What sonnet lost on the nine-change form, one sitting: part 6 (it moved `cold` before `cost` in the `--by-model`
JSON, a real break) and part 8, which was the sheet's fault: "the cache rates stay as they are" could be read as the
cache dollars staying. Turn 8 now says the rates multiply the input price of the call's day; no sonnet sitting has
lost a check since.

## What this says about the next candidate

- Changes with a clear rule, one a turn, in one file: sonnet passes them every time, also with exact-money and
  junk-input rules. More rules of that kind are not likely to bring sonnet down.
- What did cost haiku checks was a later change breaking an earlier one. More such crossings were tried on
  2026-11-28 (the deeper sheet): they took haiku from 6 of 10 to 1 of 10 and did nothing to sonnet (5 of 5).
- So a headroom task for sonnet is still owed, and it has to be another kind of task: asks that leave the rule to be
  found in the repo, or work that is hard in itself. That is a guess, not a result.
- For haiku, a sheet between the two (the first six changes and two or three of the later ones) should land nearer
  3 in 10. Not run.
