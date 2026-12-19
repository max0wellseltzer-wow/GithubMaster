---
name: recall-probe-full
description: Compare how much a session keeps after no step, a compaction, and a clear, using 10 planted files and 3 arms. Use when a memory or compaction piece needs a firm score before it is kept or dropped. Costs many model sessions; asks before it runs.
---

# Recall probe (full)

The full probe plants coded facts in ten real repo files and tests three arms: the session as it is (none), the
session after a compaction, and a fresh session after a clear. It scores each arm on the same codes, so the arms
differ only in what happens after the read.

## Steps

1. Tell the user the cost before it runs: three arms, each with at least one model session, plus a fork for the
   compaction arm. Name the model (default `haiku`). Ask: "Run the full recall probe with 3 arms? (yes or no)". Stop and wait for yes.
2. On yes, use a new empty folder outside the repo:
   ```bash
   OUT="$(mktemp -d)"
   python -S -B {{GHM}}/loadout/kits/remember/compact/compact.probe/recall_probe.py --from . --out "$OUT" --arm none=none --arm compact=compact --arm clear=clear --files 10 --model haiku
   ```
   Add `--arm <label>=<step>+<piece install.py>` to test an installed piece in one arm (for example a compaction hook).
3. Read the lines it prints, one per arm, with the cost of each call.
4. Give the report in this shape:

```
RECALL PROBE (full)
files:   10
arms:    none, compact, clear
none:    right <n> unknown <n> wrong <n>   cost <usd>
compact: right <n> unknown <n> wrong <n>   cost <usd>
clear:   right <n> unknown <n> wrong <n>   cost <usd>
verdict: <which arm keeps most; the gap in facts>
out:     <folder path>
```

## Rules

- Ask before the run. Every arm costs model calls, and the total is not small.
- The probe never edits the repo: it works on copies in the output folder.
- One run is one sample. A gap of one or two facts can be chance: repeat the run before deciding on it.
