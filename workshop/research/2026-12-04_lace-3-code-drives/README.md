# Code drives Claude: one model call from a script vs an agentic session (2026-12-04)

What this page holds: the same two bug fixes done by an agentic `claude -p` session and by a script that gathers
the context itself and calls the model once. 12 real runs, haiku.

## Why

`../2026-12-04_lace-0-self-autopsy`: every model call re-reads the whole context, so the number of round trips
drives cost, and most round trips were find calls. If code can do the finding (run the tests, read the imported
files), the model only has to think once.

## How

- `drive.py`, on a fresh temp copy of each fixture in `../2026-11-25_harness-stacking/fixtures/` (`task1-cart`,
  `task2-inventory`: small Python projects whose pytest suites fail).
- **agentic**: `claude -p "The tests in this folder fail. Fix the code..."` in the copy, edits accepted, pytest
  allowed, web and subagents off. The model explores, runs and edits by itself.
- **driver**: the script runs pytest, collects the failure text and the source of the package modules the tests
  import (and what those import, found with `ast`), and calls `claude -p` once from an empty folder with no tools,
  no MCP, no slash commands and no settings sources. It writes back the files the model returns (never a `test_`
  file) and reruns pytest. If tests still fail it retries once with the new failure text.
- Right = every test passes AND every test file is byte-identical to the fixture's. Cost = `total_cost_usd` from the
  JSON each `claude -p` returns. Arm order alternates by rep and fixture. 3 reps each.

## Results (`rows.jsonl`; `python -I -B drive.py --table rows.jsonl`)

| fixture | arm | runs | right | median tokens | median calls | mean $ | $ per right |
|---|---|---|---|---|---|---|---|
| task1-cart | agentic | 3 | 3/3 | 121,291 | 10 | 0.0048 | 0.0048 |
| task1-cart | driver | 3 | 3/3 | 4,670 | 1 | 0.0006 | 0.0006 |
| task2-inventory | agentic | 3 | 3/3 | 124,869 | 8 | 0.0045 | 0.0045 |
| task2-inventory | driver | 3 | 3/3 | 9,326 | 2 | 0.0012 | 0.0012 |

The agentic runs used 47 tool calls (19 Bash, 19 Read, 9 Edit). Two Bash calls (2 of 47, both in task1-cart
runs) were refused by the harness ("A variable in this command can't be checked before it runs"), so the agentic arm
paid for two blocked round trips. Driver task2 needed its one retry in all three runs.

## What it says

- **Same correctness at about 4 to 8 times less money (task2 is 3.8x) and 13 to 26 times fewer tokens.** Most of the agentic tokens are
  cache reads of a start load (tool schemas, system prompt) that the driver mostly avoids: `--tools ""`, the other switches and the empty
  folder remove most of it. A system prompt still remains (the "say ok" floor below is 7,784 tokens, above the driver's
  4,670 median on task1; not reconciled).
- **Most of the saving comes from removing the start load, not from doing the finding in code** (see the lean arm
  below). Fewer round trips are the smaller share. Both arms used haiku. The driver's prompt differs from the agentic
  one (it carries the failure text and sources), and that was not controlled.
- This holds only for small fixtures where the imports reach the cause. `../2026-12-04_lace-4-driver-limits` found
  the driver right in 0 of 9 runs when the cause lies outside the imported files, and lean sessions the robust
  option. The start-load audit (`../2026-12-04_lace-1-start-load`) found
  none of our own start pieces safe to cut, and filed the built-in tool list as "not ours". The next section shows
  that the tool list can be cut per run (`--tools`), and that it is about half of this gap.

## Where the gap comes from (`rows-lean.jsonl`, 6 more runs)

A third arm, **lean**, is the agentic session with only Read, Edit, Write, Bash, Grep and Glob, no MCP, no slash
commands and no settings sources (`drive.py --arms lean`). Same prompt, same fixtures, haiku, 3 reps.

| fixture | arm | right | median tokens | median calls | mean $ |
|---|---|---|---|---|---|
| task1-cart | agentic | 3/3 | 121,291 | 10 | 0.0048 |
| task1-cart | lean | 3/3 | 46,860 | 10 | 0.0022 |
| task1-cart | driver | 3/3 | 4,670 | 1 | 0.0006 |
| task2-inventory | agentic | 3/3 | 124,869 | 8 | 0.0045 |
| task2-inventory | lean | 3/3 | 38,266 | 6 | 0.0019 |
| task2-inventory | driver | 3/3 | 9,326 | 2 | 0.0012 |

- **The start load is the bigger part of the gap.** Lean makes the same or fewer calls than agentic (median 10 vs 10 on task1, 6 vs 8 on task2), yet costs about
  half: 62% (task1) and 79% (task2) of the agentic-to-driver gap goes with the start load, by cost (by tokens: 64% and 75%). The rest is round trips.
- **Nearly all of that start load is the built-in tool list.** Context at the first call, from a "say ok" run in an
  empty folder, one switch at a time (haiku):
  - default: 26,120 tokens
  - `--tools` with the six tools: 7,785
  - `--strict-mcp-config`: 26,120
  - `--disable-slash-commands`: 24,212
  - `--setting-sources ""`: 20,822
  - all four switches: 7,784

  The fixture sessions started at 22,680 (agentic) vs 7,836 (lean).
- This confirms what the repo already found, from a different direction: `workshop/vaults/wayfinder/first-whole-preset/15-what-the-prefix-costs.md`
  (`tools.lean` took a bare start from 32,998 to 16,027 tokens and carried most of lean-long's saving). It is not a new lever.
  What is new is the split: on a small bug fix, the tool cut alone is about half the bill, and removing the session
  takes most of the other half.

## Limits

- The tests fully specify the fix, the fixtures are tiny (a few files), and `imported_sources` finds every file that
  needs changing. A task whose cause lies outside the imported files, or that has no failing test, does not fit.
- haiku only, 3 reps, 2 fixtures.
- A milder form of the same idea was tried before: a SessionStart hook that hands an agentic session the failing
  tests and the files they import (`../2026-11-25_harness-stacking`, "Tried and not adopted": "-40% more on one-shot
  bug fixes, ~0 on long sessions", wording as written there). The driver goes further: it removes the session, not
  just its first finds.
- [IMAGINED] A real use would be a `fix-tests` command that tries the driver first and falls back to an agentic
  session when the retry fails. Not built.
