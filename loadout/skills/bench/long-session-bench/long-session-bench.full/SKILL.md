---
name: long-session-bench-full
description: Runs the six-step conversation five times per arm on sonnet for a receipt on a late-turn cost change. Use before claiming a long-session saving, after long-session-bench-cheap. Costs several dollars; asks first.
---

# Long session bench (full)

The receipt form of the six-step conversation: five repetitions of each chosen arm, each run graded step by step by hidden
checks. The receipt rule is then judged on the rows.

## Cost (say this, then ask)

- About $0.10 per run on sonnet (the same measure as `long-session-bench-cheap`).
- Total: arms x 5 x about $0.10. Five arms is about $2.50 plus overhead. Show the total before you ask.
- Ask: "Run <arms> x 5 repetitions on sonnet, six steps each? About $<total>." Wait for yes.

## Steps

1. Choose the arms (2 to 5), each named `L-<arm>` from `run_long.py`. Include `L-plain` or the bare arm as the base.
2. Run with a scratch rows file and runs folder outside the repo:
   ```bash
   RUNS_DIR=<scratch>/ghm-runs PAR=4 python3 -B {{GHM}}/workshop/research/2026-11-25_harness-stacking/kit/run_long.py <scratch>/long-full.jsonl 5 sonnet L-plain L-<arm>
   ```
   Runs are in parallel (PAR is the number at once). Lower PAR if the machine slows.
3. Read the rows: per arm, passes of five, steps passed, cost and context. A run that fails a step is a fail for that arm.
4. Judge the cost with the receipt rule: the rows hold one arm per line with its cost; check every base run costs more than every arm run.
5. Report the late-turn cost change only if every arm run passed all six steps.

## Report

```
ARMS:     bare <p>/5 pass, $<mean>; <arm> <p>/5 pass, $<mean>
RECEIPT:  <arm>: yes | no (<why>)
CONTEXT:  <arm> context <x> vs <y> (from rows)
ROWS:     <scratch path to the rows file>
```

## Rules

- Every step graded by its hidden check counts. A late-turn fix that passes five steps and fails step six is not a fix.
- Keep the rows file outside the repo and out of commits.

## When

Run the six-step conversation under the chosen arms five times each on sonnet, so a late-turn cost change can be judged with a receipt. Use before claiming a long-session saving, after long-session-bench-cheap gave a lead. Costs real money - several dollars or more; asks first.
