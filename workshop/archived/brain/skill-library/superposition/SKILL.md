---
name: superposition
description: The geologist's law of superposition applied to an append-only log - later lines must not be older than earlier ones. Finds the MINIMAL set of out-of-order lines (the complement of the longest non-decreasing subsequence of timestamps), says how far each sits outside the order and whether it is older than a line above or newer than a line below, flags overturned folds (3+ lines whose time runs backwards, a block pasted in reverse) and gives CONFORMABLE, INTRUDED or OVERTURNED. Use this whenever a chain, ledger, progress file, MAX_PROMPTS file or any JSONL log was merged, hand-edited, backfilled or restored, when timestamps look shuffled, or before trusting a record's order for a time-based result. Pairs with sediment (gaps) and chain-fork-guard.
---
# superposition

## Pitch [IMAGINED]
Steno's law (1669): in undisturbed rock the lower layer is older. When a younger rock sits under an older one,
something intruded or the strata were folded over. An append-only log is a rock column written by tools; a line
older than the line above it is an intrusion - backfilled by hand, merged in from another branch, or a block
pasted upside down.

## Mechanism [REAL]
The smallest set of lines whose removal leaves the timestamps in order is exactly the complement of a longest
non-decreasing subsequence (patience sort, O(n log n)). Each intrusion's displacement is measured against the
ordered lines only. When two equally small sets exist (e.g. 10, 20, 15, 30 - blame 20 or 15) one is reported; the
count is still minimal. Closest live skill: sediment (an append-only layered store that finds unconformities = time
GAPS); it never audits an existing file's ORDER. chain-fork-guard compares two histories; this reads one.

## Procedure
1. `python superposition.py <log>` (JSON lines: `--field time_utc`; text lines: the first ISO timestamp).
2. `--slack 2s` when several writers with slightly different clocks append to one file.
3. INTRUDED: open the listed lines and find who wrote them and how (a merge? a hand edit?). OVERTURNED: a block was
   pasted reversed. Do not "fix" a chain by reordering - report it (chain-fork-guard rules).

## Tool
```
python superposition.py C:\Autotrade\shared\writer.chain.jsonl
  CONFORMABLE: 410 timed lines (0 untimed), 0 intrusion(s), 0 overturned fold(s)
python superposition.py log.jsonl --slack 2s [--json]
  INTRUDED: 5 timed lines (1 untimed), 1 intrusion(s), 0 overturned fold(s)
    INTRUSION line 4: 2107s older than a line above
python superposition.py --selftest     # 15 PASS lines
```
Exit 0 CONFORMABLE, 1 INTRUDED / OVERTURNED, 2 bad input. Read-only.

## Real run (2026-10-16, read-only)
writer (410), registry (680), packets (87), cadence (18), fascination (139) chains and data/nightly/NIGHTLY_LOG.jsonl
(41): all CONFORMABLE. The live chains have never been reordered - a baseline to compare after the next merge.

## Proof
Round 1 planted 10, caught 7 (slack boundary, integer-millisecond JSON times and displacement measured against
intrusions were untested) - 3 tests added; round 2 planted 10, caught 10.

## Provenance
skill-foundry dry run 2026-10-16: `superposition: PASSES ALL GATES (dry run - nothing created)` (top finder hit
time-semantics-contract norm 0.21). metaphor.py on the reduced mechanism: BUILD.

Pairs with sediment, chain-fork-guard, uncommitted-record-sentinel, riffle-check.
