# keel against the default (bone-ledger), 2026-12-18

`keel` (`loadout/kits/remember/keel/keel.os`, preset `loadout/presets/experiments/keel/keel.json`) is a context/data
system. Hooks keep the owner's words, edits, checks and obligations as data. Only a budgeted register enters the
context, and only at session boundaries. A conflict check fires when new owner words override old ones. A Stop gate
holds a session while an obligation is open.

## Held-out three-session exam (tally, hard sheet, haiku, paired rounds on one exam copy)

Harness: `workshop/research/2026-12-17_start-layers/heldout/tally_arms.py` (`TALLY_HARD=1 TALLY_MODEL=haiku`), with
the arm order shuffled per round. Rows: `rows-hard.jsonl`. No run read the answer key (KEY-7Q4 canary: 0 of 16).

| Arm | Checks per run (of 9) | Perfect | Mean | $ a task | Tokens a task |
|---|---|---|---|---|---|
| **keel** | 9, 9, 9, 9, 8, 9, 8, 9 | 6 of 8 | **8.75** | **$0.0229** | **442k** |
| bone-ledger | 9, 7, 7, 9, 6, 9, 9, 9 | 5 of 8 | 8.12 | $0.0285 | 510k |

Rounds 1-4 ran keel's first version. Rounds 5-8 ran it after one fix: `defer` hands an obligation on instead of
closing it. In round 2, session 2 deferred changes 4 and 5 to get past the gate, and that closed them; session 3
had to reopen one.

**What failed, by kind:**
- bone-ledger: R5 + R6 left undone 2 times (session 3 stops early, as in the start-layers RESULTS §6-7). R4/R7
  missed the session-2 correction once (decimal comma), and R5 + R6 were undone in that same run.
- keel: R2 once (a code bug: a repeated discount code raised). R6 once, where session 3 did edit the README and got
  it wrong.
- keel never left an owed change undone, and never missed the session-2 correction. Those are the two failure kinds
  it was built for.

**Cost:** keel cost 0.80x bone-ledger a task and used 0.87x its tokens, despite the gate's extra turns.

**What this does not show:** 6 perfect runs of 8 against 5 of 8 is inside noise. The mean (8.75 against 8.12) and
the failure kinds favour keel. The cost gap held in all 8 rounds. Next: GHM's own default bar (`soupGHM.py proven
keel`, headroom exam against bare) and a long real session.
