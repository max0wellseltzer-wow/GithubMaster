---
name: cache-hit-audit-rows
description: Checks recorded bench cache figures against the transcripts on disk. Use after a benchmark run, when its cache figures are questioned, or to check rows match transcripts.
---

# Cache hit audit (rows)

The benchmark keeps one row per question per arm in `workshop/bench/usage.d/`. Some rows name the transcript they
came from. This checks those rows against the transcript still on disk, and reports the cache share by arm.

## Steps

1. Run the check on the benchmark's usage file:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/limit/cache/cache.probe/cache_probe.py --rows {{GHM}}/workshop/bench/usage.txt
   ```
2. Read the share by arm. Read the exit code: 0 means every row that names a transcript still matches its input
   side (read, written, fresh); 1 means at least one does not match.
3. For each mismatch, name the row (its question and arm) and the two numbers that differ. Do not correct the
   file.
4. Report the cache share per arm next to the rows that matched.

## Report

```
ROWS:    <n> rows name a transcript; <n> on disk; <n> match
shares:  <arm>: <percent> of first requests read from cache
mismatch: <row: question, arm, read/written/fresh recorded vs on disk>, or none
```

## Rules

- A row whose transcript is gone is "not checked", not "wrong". If the tool says no row names a transcript on disk, report "nothing checked" and stop.
- Read only. The usage file is never edited by this skill.

## When

Check the benchmark's recorded rows against the transcripts still on disk, and show the share of each arm's first request read from cache, to confirm a benchmark's numbers. Use after a benchmark run, when its cache figures are questioned, or to check that recorded rows match their transcripts.
