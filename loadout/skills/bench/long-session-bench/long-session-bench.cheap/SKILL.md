---
name: long-session-bench-cheap
description: Runs a few graded six-step conversations on sonnet to see if a setting holds late in a long session. Use for a quick check of a late-turn cost fix. Real sessions, about $0.10 a run; asks first.
---

# Long session bench (cheap)

Six steps in one conversation (resumed each time), each step graded by a hidden check, with the run's total cost
and context. Late turns are where cost builds up, so this shows whether a setting holds up at step six.

## Cost (say this, then ask)

- About $0.10 per run on sonnet: the 6-step session measured $0.114 under one arm and $0.094 under another, six runs each
  (loadout/kits/test/tests/tests.autotest/install.py, its bench note).
- This mode: one repetition, two arms: about $0.20 plus overhead. Ask: "Run 1 repetition of 2 arms, 6 steps each, on sonnet? About $0.20." Wait for yes.

## Steps

1. Pick two arms. Arm names are `L-` followed by the arm list in `workshop/research/2026-11-25_harness-stacking/kit/run_long.py`
   (for example `L-ghm` and `L-plain`). Check the name exists there first.
2. Choose a scratch file for the rows, outside the repo, e.g. `<scratch>/long.jsonl`, and a runs folder:
   ```bash
   RUNS_DIR=<scratch>/ghm-runs PAR=2 python3 -B {{GHM}}/workshop/research/2026-11-25_harness-stacking/kit/run_long.py <scratch>/long.jsonl 1 sonnet L-ghm L-plain
   ```
   Arguments: output file, repetitions, model, then the arms.
3. Read each printed line: arm, the six step results (1 passed, 0 failed), the context size and any error.
4. Read the file: each row has `pass_` (all six steps and the hidden test passed) and `cost`.
5. One repetition is a lead. For a receipt use `long-session-bench-full`.

## Report

```
ARMS:     <arm>, <arm>: steps passed <s>/6 per run, pass <p>
COST:     <arm> $<cost>, <arm> $<cost>
LEAD:     yes (1 repetition) | receipt ready
```

## Rules

- A run that passes five of six steps is a failure for the setting, not a partial pass. Say which step.
- Keep the rows file outside the repo.

## When

Run a few six-step conversations in one session, graded by hidden checks after each step, on sonnet with one or two arms, to see whether a setting holds up late in a long session. Use for a quick check of a late-turn cost fix. Starts real sessions; about $0.10 a run; asks first.
