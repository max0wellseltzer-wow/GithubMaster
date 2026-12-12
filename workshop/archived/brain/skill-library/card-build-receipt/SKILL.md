---
name: card-build-receipt
description: Keep one receipt per built plan card (GTnnn) - the red run (must show failures), the green run (passes, no failures, the red tests no longer failing), tests.json ids added since the start, plants N of M killed from tools/plant.py's output, the project check (CHECK PASSED as the last line, not quoted), the commit sha and whether a remote branch contains it - with READY / NOT READY and named problems (RED_NOT_RED, PLANTS_NOT_ALL_KILLED, NO_IDS_ADDED, CHECK_NOT_PASSED, NOT_PUSHED ...); then build the commit message from the receipt and verify that every number in a message is a number the receipt holds. Its audit mode reads a LANDED commit (read-only) and checks what the commit itself can show: tests.json ids added and total, plant cases committed, "Plants N of N killed" and "(N registered tests)" claims, pushed or not, which card red tests are registered, and the message numbers only a run log could back. Use this whenever you build a card red/green/register/plants/check/commit/push, before writing a card's commit message or #41 note, when Max asks whether a landed card really did what its message says, and when auditing a batch of landed cards. Glue over land-a-change, plant-ledger, tests-json-registrar and numbers-pass (companions, unchanged).
---

# card-build-receipt

From the 2026-10-19 build session (skill-mine report, candidate #12). About 30 cards (GT07..GT179) were built by
the same pattern - red, green, register, plants, check, push - with per-card scratch scripts (build\reg.py,
build\param_ids.py) and more than 20 hand-written msg_*.txt commit messages whose numbers were copied by hand from
outputs. E84 (the ADX bars) came from a live tick only after the card had landed. The report rated this "weak
unless glued": the value is one file per card holding every stage's evidence, and a message that cannot carry a
number the evidence does not.

## Procedure

1. `python receipt.py start GT42 --repo C:/Autotrade/tv-blend --dir <scratch>/receipts` (snapshots tests.json ids).
2. Write the red tests, run them, save the output, record: `receipt.py red GT42 --log red.txt` (or `--cmd "..."`).
   RED_NOT_RED means a red test is green before the change: fix the test, not the receipt.
3. Build; `green`, then `tests` (ids added), `plants --log plants.txt` (plant.py's output), `check --log check.txt`.
4. `receipt.py show GT42` must say READY except NO_COMMIT / NOT_PUSHED; then `msg GT42 --title "..." --out msg.txt`,
   add your prose, and `verify GT42 --msg msg.txt` (any extra number must come from the receipt, or be cut, or be
   backed by a saved log you name).
5. Commit and push (land-a-change), then `commit GT42`; `show` must say READY.
6. After the fact: `receipt.py audit --repo <repo> --sha <sha> --plan C:/Autotrade/plans/PLAN.md`.

## The tool

```
python receipt.py start|red|green|plants|tests|check|commit|show|msg|verify GT42 [--dir receipts] ...
python receipt.py audit --repo C:/Autotrade/tv-blend --sha f6fbd2f [--card GT39] [--plan PLAN.md] [--json]
python receipt.py --selftest                       # 9 checks (uses a temporary git repo)
```

Pure stdlib plus the git command. Writes only the receipt JSON under `--dir`; `audit` writes nothing. `--cmd` runs
a command in the receipt's repo without a shell (PYTHONDONTWRITEBYTECODE=1) and keeps the log's last lines.

## Receipt (real run, 2026-10-19, read-only audit of two landed tv-blend commits)

```
AUDIT GT39 f6fbd2f9ada8 GT39: one-pass causality certificate by streaming (Stream == batch at every bar)
  tests.json 298 -> 303 (+5)
  plant cases committed 4; pushed True
  card red test test_stream_equals_batch_bitwise_for_ema_and_rolling_z: registered
  MATCH: Plants 4 of 4 killed
  MATCH: (303 registered tests)
  numbers in the message the commit cannot show (need a run log): ['500', '407', '93', '124', '131']
AUDIT GT40 dbff9a76c900 GT40: canon's five rules are locally confluent, checked by critical pairs to depth 3
  tests.json 303 -> 303 (+0)
  plant cases committed 5; pushed True
  card red test test_every_critical_pair_of_the_canon_rules_is_joinable: NOT REGISTERED
  numbers in the message the commit cannot show (need a run log): ['6055', '18439', '22550']
```

Checked by hand: GT40's five `canon_confluence_*` ids reached tests.json one commit later, in 8a55bbf ("ask: the
V9 front door ..."), so dbff9a7 by itself would fail tv-blend's `tools/registered_tests.py` step. GT39's "500 / 407 /
93 / 124 of 131" are fixture-run numbers that no file in the commit records; a receipt with the run's log would
back them.

## Uses and limits

- Parsing is pytest's summary line (`N failed, M passed`, `FAILED id` lines with -rf), plant.py's `N of M killed`
  and the check scripts' final `CHECK PASSED` / `CHECK FAILED: step`. Other runners need their own log shape.
- `verify` compares numbers as text: "4" in the message is backed by any 4 in the receipt, so it catches invented
  and stale numbers, not a right number in the wrong sentence (numbers-pass / numbers-auditor read meaning).
- Ids, shas, dates, versions and file names are not counted as claims; a bare count inside prose is.
- The audit's red-test check matches tests.json ids by suffix (`canon_confluence_<name without test_>`), the
  registration style of these repos.
