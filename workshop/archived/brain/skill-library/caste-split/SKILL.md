---
name: caste-split
description: "Organize parallel code like a eusocial colony: many WORKERS that only compute (read-only), ONE writer (the queen) that applies every write. Finds code where several processes or threads write the same database or file (caste_audit.py), then splits it into compute() that returns pending writes and apply() that one process runs, proved identical and measured at full size. Use this whenever code runs a ProcessPoolExecutor, multiprocessing Pool or threads that touch SQLite or shared files, when adding workers did not make a job faster, when a nightly or batch job is slow or times out, when SQLite says 'database is locked', when retries of failed writes appear, or when Max asks for faster code, parallel speed-ups, eusocial or colony-style organization. Pairs with speed-proof (the benchmark and the equality proof), measure-first, plant-the-bug and fission."
---

# caste-split

A honeybee colony has thousands of foragers and ONE queen who lays. Foragers never lay; they bring food home and the
queen turns it into the next generation. Code that runs work in parallel gets the same choice, and the wrong one costs
far more than it seems: two processes that both write the same SQLite file take turns holding its lock, and every turn
the other one waits.

**The scar (2026-10-22, the screener's nightly refresh-cache).** The nightly ran 2 worker processes, each writing the
same 19 indicator databases and the latest table, each holding its locks across 400 writes. On the full-size 6.4 GB
cache, 2 workers updated 20 stocks a minute; ONE process updated 120-174. A night of one-bar updates took 12.9 hours
where one writer needs about 1.5. Worse, a write that timed out left the latest table a bar behind for that stock while
its indicator database moved on, and the retry then found the stock "CURRENT": stale values with no error. Adding
workers made it 6-9x slower AND wrong.

## The method

1. **Find the colonies with many queens.** `python caste_audit.py <tree>` lists every function handed to a pool or a
   thread whose body (or a function it calls, one level down) writes: SQL that changes data, `.commit()`, `open(..., 'w'
   /'a')`, `write_text`, or a call named append*/save*/upsert*. Each is a CANDIDATE. Review each: a worker writing a
   file nobody else touches is fine; a shared database, chain or table is not.
2. **Measure at full size before believing anything.** Contention barely shows on a small sample (on 200 stocks with
   small databases, 2 workers were still 1.15x FASTER); it appears at real size. Run the real job's shape on a copy of
   the real data, old code against new, same stocks or disjoint equal sets, wall seconds for parallel code. Delete the
   copy afterwards if the disk is tight.
3. **Split the castes.**
   - `compute(item) -> (statuses, Work)`: reads only (SQLite `?mode=ro` connections in workers), returns every write it
     WOULD make, in order. No commit, no file written.
   - `apply(Work)`: the only code that writes, run by one process, in the order compute recorded them.
   - The old single-call API stays as `compute` then `apply`, so every other caller and test keeps working.
   - The writer creates every file and schema BEFORE starting the workers, so a read-only worker never has to create
     anything.
   - An error inside compute leaves NOTHING written for that item (better than the old half-write).
   - While you are in there, read shared inputs once per item (the colony's food is carried home once): one parse, one
     hash, one quality check, one latest-row write per item instead of one per sub-task.
4. **Prove nothing else changed** (speed-proof): fingerprint everything the job writes - every table, every row, keyed
   by column NAME (two processes add columns in different orders), with file metadata (size+mtime keys) left out - and
   require IDENTICAL against the old code, single-process AND with workers.
5. **Plant the bugs only a caste split can have**: apply() skips one op; a worker writes; the writer applies ops out of
   order; the merged latest row loses an earlier key. Each must turn a test red.
6. **Report** CPU seconds for the single-process change and wall seconds for the parallel one, separately, with the
   machine named. Say what was NOT split and why.

## The tool

`caste_audit.py` (stdlib, static, runs nothing it reads): `python caste_audit.py <tree> [--json]`, `--selftest` (7
checks: a computing worker is clean; SQL writes, commits, a write one call down and thread targets are found; virtual
environments are skipped).

## Scars (add one line per incident; never shorten)
- 2026-10-22 2 writers on 19 shared SQLite files: 20 stocks/min against 120-174 for one writer, and stale latest rows
  after lock timeouts -> workers compute, one writer applies; measure at full size, never on a small sample.
- 2026-10-22 a fingerprint compared table rows by column POSITION and called identical data different, because two
  processes had added the columns in a different order -> key every row by column name.
