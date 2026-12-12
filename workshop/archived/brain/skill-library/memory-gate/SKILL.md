---
name: memory-gate
description: Run a job too big for the 3.9 GB PC's current free RAM without OOMing or babysitting - arm a watcher that polls free memory, auto-fires the job the instant the box has headroom (and the pen is free, if landing), and otherwise reports DEFERRED honestly with the last reading. Carries the integrity rule that you must NEVER shrink or alter a pre-registered test (universe, lookback, dtype) just to make it fit memory. Use before a full-panel load, a big matrix op, or any heavy run when free RAM is tight, and whenever a run is blocked on memory. Pairs with long-job, chain-the-queue, pre-register.
---

# memory-gate

On a 3.9 GB box shared with other sessions, a heavy job either waits for room or crashes the machine. Turn "blocked" into "armed": let the job fire itself when the box frees, and report a real number either way.

## The gate (defer honestly, auto-fire)

1. **Measure the headroom the job needs** once (a full stock panel ~ needs ~1 GB free). Set a threshold.
2. **Arm a watcher, don't run blind.** Poll free RAM on an interval - `wmic OS get FreePhysicalMemory` (KB) - and:
   - when free RAM is above threshold (AND the pen is free, if the job will land) -> FIRE the job, capture its exit;
   - else keep waiting up to a time budget, then exit with `DEFERRED` and the LAST free-RAM reading, so Max sees the real state, not "still waiting".
3. Run the watcher in the background; you are notified when it fires or defers. No polling replies, no OOM.

This is the resource sibling of chain-the-queue: the queue keeps moving, the heavy step self-schedules.

## The integrity rule (the half that matters most)

**Never shrink or alter a PRE-REGISTERED test to make it fit available memory** - not the universe, not the lookback, not the dtype (e.g. float64 -> float32 changes the t-stats), not the symbol count. The bar was set against the test AS REGISTERED; deforming it to fit the box silently changes what you measured and corrupts the verdict. Defer the test and run it as registered when there is room. If it truly never fits here, run it in the cloud or on a quiet box - do not squeeze it. (See pre-register.)

## The tool (ships with this skill)

`mem_gate.py` (in this skill's folder) is the gate, generalized and tested - use it instead of hand-rolling a watcher:

```
python mem_gate.py --need-mb 1000 --budget-min 240 -- python experiments/longhold_reversion.py
python mem_gate.py --need-mb 1000 --require-pen-free -- <landing cmd>   # also wait for tv_core.writer NONE
python mem_gate.py --selftest                                          # 5/5 self-checks (can fail)
```

It polls free RAM (psutil -> wmic -> PowerShell CIM -> /proc/meminfo), fires the command the instant free MB >= `--need-mb` (and, with `--require-pen-free`, the pen reads NONE), passes the command's exit code straight through, and otherwise prints a line starting `DEFERRED` with the last reading after `--budget-min`. Deferral exits 0 - it is an honest wait, not a failure. Run it in the background; you are notified when it fires or defers.

## Proof (this workspace, 2026-10-13)

The longhold-reversion test loads a ~12k-stock x 5y panel needing ~1 GB free; the box sat under ~400 MB free for 7 hours (concurrent sessions + a nightly wave). The run was armed behind a RAM+pen watcher set to auto-fire the instant the box cleared 1 GB, and it reported DEFERRED with the last reading each time it did not. The test was NOT shrunk to fit - the pre-reg stayed frozen and will run as registered when the box frees.
