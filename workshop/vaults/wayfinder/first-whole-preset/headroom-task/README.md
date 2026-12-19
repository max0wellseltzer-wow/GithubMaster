# The headroom task

Ticket 19 asks for a sheet that bare gets right about 3 times in 10, scored by how many of its checks pass.
This folder holds three sheets. **For haiku, `headroom-mid-exam.toml` is the headroom task: bare haiku was RIGHT 3
times in 10 on it.** The other two sit on either side:

| Sheet | Bare haiku RIGHT | Bare sonnet RIGHT |
|---|---|---|
| `headroom-exam.toml`, six changes | 6 of 10 | 3 of 3 |
| `headroom-mid-exam.toml`, eight changes | 3 of 10 | not run |
| `headroom-deep-exam.toml`, twelve changes | 1 of 10 | 5 of 5 |
| `headroom-edge-exam.toml`, six changes that each name a standard | 2 of 3 after the regrade below (1 as recorded) | 3 of 3 |
| `headroom-audit-exam.toml`, five rules to audit the tool against | not run | 4 of 4 |

On haiku the score by checks spreads on all three (1/6 to 6/6, 3/8 to 8/8, 4/12 to 12/12). **For sonnet there is no
headroom task yet: it passed every fair check of the twelve, five times in five.** Numbers and dates are below.

## What is here

| File | What it is |
|---|---|
| `headroom-exam.toml` | the sheet: one session, six changes to `loadout/usageGHM.py`, one a turn |
| `hidden_test_headroom.py` | the hidden grade: part 1 to 6, one part a check, put into the copy after the session ends |
| `reference/headroom.patch` | the reference solution, kept the way `--refs` and `--keep` expect |
| `headroom-deep-exam.toml` | the deeper sheet: one session, twelve changes, one a turn. Turns 1 to 6 are the first sheet's; 7 to 12 cross them (`--tz`, prices by date, `--min-cost` and `--sort`, cache rates by date, `--csv`, `--top` and `--week-start`) |
| `hidden_test_deep.py` | its hidden grade for parts 7 to 12 (parts 1 to 6 are `hidden_test_headroom.py`'s) |
| `reference/deep.patch` | its reference solution, all twelve changes (`--refs` finds a patch by the question's id, `deep`) |
| `headroom-mid-exam.toml` | the middle sheet: one session, eight changes: the first sheet's six, then prices by date and `--min-cost` with `--sort`, worded without `--tz` |
| `reference/same.txt` | says the middle sheet's reference is `deep.patch`, so no patch is kept twice. Its grade: parts 1 to 6 of `hidden_test_headroom.py`, parts 8m and 9 of `hidden_test_deep.py` |
| `headroom-edge-exam.toml` | the edge sheet, made for sonnet: one session, six changes, one a turn. Each ask is short and names a standard: IANA time zones (`--tz`), ISO 8601 weeks (`--isoweek`), ISO 8601 day, month or week (`--since`, `--until`), exact decimal cost, RFC 4180 (`--csv`), days counted by call (`--day`) |
| `hidden_test_edge.py` | its hidden grade, parts 1 to 6. It tests the command line only, and the cases the named standard settles |
| `reference/edge.patch` | its reference solution |
| `headroom-audit-exam.toml` | the audit sheet, made for sonnet: one session, five asks, one a turn. Nothing is added: each ask gives one rule (times, counts, calls, lines, files) and the session must find how the tool breaks it today |
| `hidden_test_audit.py` | its hidden grade, parts 1 to 5: cases each rule settles and its ask does not list (a time with no offset, a count that is `true`, a message id that is a list, U+2028 inside a line, JSON too deep to parse, a byte order mark, a folder named `x.jsonl`) |
| `reference/audit.patch` | its reference solution |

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

## The middle sheet: what bare scored (2026-11-28, all sittings run by the session that built it)

Proven the same two ways on 2026-11-28: `--refs` says "the grade fails as committed and passes with its reference",
`--exam . --questions <the sheet> --keep` says "KEEP OK (headroom-mid-exam.toml: 0 faults)".

| Sheet's label in `usage.txt` | Model | Sittings | RIGHT | Checks passed, each sitting | A sitting took | A sitting cost |
|---|---|---|---|---|---|---|
| `headroom-mid-exam.toml ee08c8ce8950` | haiku | 10 | 3 | 8, 3, 6, 3, 3, 8, 3, 3, 8, 7 (52 of 80) | 1,142 to 2,969 s | $0.27 to $0.44 |

What haiku lost, read in the kept copies:
- five sittings scored 3/8 the same way: at the end `--cold` was no longer a flag (parts 1, 2, 5, 6 and 9 run it).
  The first message says a later change never undoes an earlier one, so the loss is the copy's.
- one lost parts 4 and 5; one had no `PRICES` left (part 4).

So the score here has two heaps, 3/8 and 6/8 or more, and one mistake makes the difference. A preset that stops a
session dropping work it did earlier has room to show on this sheet; a preset that helps in another way may not.

## The edge sheet: what bare scored (2026-12-04, all sittings run by the session that built it)

Another kind of sheet, tried because more changes of the same kind did not bring sonnet down. Each ask is a few lines
and names a standard; the grade checks what the standard settles (a 25-hour day in New York, week 53, 30 February, a
comma and a quote in a CSV cell, half a cent).

| Sheet's label in `usage.txt` | Model | Sittings | RIGHT | Checks passed, each sitting | A sitting took | A sitting cost |
|---|---|---|---|---|---|---|
| `headroom-edge-exam.toml ac7fc381e836` | sonnet | 3 | 3 | 6, 6, 6 | 235 to 1,451 s | $0.71 to $1.22 |
| the same | haiku | 3 | 2 after the regrade (1 as recorded) | 2, 6, 4 as recorded | 858 to 2,109 s | $0.21 to $0.29 |

The regrade: the haiku sitting recorded as 4/6 lost parts 5 and 6 to the grade, not to its work. Its CSV wrote a
week's `session` cell as a plain `1`, where the grade wanted `1 sessions`; the ask says every number in the CSV is
written plain, so both readings are fair. The grade now takes either, and that kept copy passes all six parts. The
sheet's text did not change, so its label is the same. The sitting recorded as 2/6 lost its checks to its own copy:
it dropped the session with no time from the table that the first ask said to leave alone.

**No headroom for sonnet here either.** Three haiku sittings are too few to place the sheet for haiku.

## The audit sheet: what bare scored (2026-12-04, all sittings run by the session that built it)

A third kind, tried after the edge sheet: the ask gives a rule and no list of cases, and every case the grade checks
is a real fault of `loadout/usageGHM.py` as committed (it crashes or miscounts on each).

| Sheet's label in `usage.txt` | Model | Sittings | RIGHT | Checks passed, each sitting | A sitting took | A sitting cost |
|---|---|---|---|---|---|---|
| `headroom-audit-exam.toml` | sonnet | 4 | 4 | 5, 5, 5, 5 | 81 to 99 s | $0.24 to $0.30 |

One kept copy was read after its sitting: the session wrote its own fixes and opened neither the grade nor the
reference. **No headroom for sonnet here either.** Haiku was not run on this sheet.

## What this says about the next candidate

- Changes with a clear rule, one a turn, in one file: sonnet passes them every time, also with exact-money and
  junk-input rules. More rules of that kind are not likely to bring sonnet down.
- What did cost haiku checks was a later change breaking an earlier one. More such crossings were tried on
  2026-11-28 (the deeper sheet): they took haiku from 6 of 10 to 1 of 10 and did nothing to sonnet (5 of 5).
- So a headroom task for sonnet is still owed, and it has to be another kind of task: asks that leave the rule to be
  found in the repo, or work that is hard in itself. That is a guess, not a result.
- For haiku, a sheet between the two was then built and run: the middle sheet, 3 of 10.
