---
name: time-loop-self-consistency
description: Check that a forward test is self-consistent with its own past - re-run the frozen signal code on today's data for the asofs already logged and diff the regenerated predictions against the ledger rows, key by key, as MATCH, DRIFT, MISSING or UNLOGGED, split drift into recent asofs (a feed revising recent bars) and older ones (code or data drift), and re-hash the frozen code against its registered hash. Use this whenever Max asks whether the forward record can be trusted, after a resume, restart or code edit near a forward signal, when TradingView or any feed may have revised bars, before scoring or quoting a forward track record, or when someone says "the predictions should regenerate". Pairs with forward-score and reproduce-before-rejudge.
---
# time-loop-self-consistency

Catalogue name: time-loop-self-consistency (#62, CROSS_POLLINATION #59, forward-score x promise-ledger).

## The problem
A forward ledger is only evidence if the predictions in it are the ones the frozen code makes. Two things break that
silently. (1) The feed revises recent bars: on 2026-10-09 the wiring work found TradingView revises recent bars
(autotrade-wiring memory, "TradingView revises recent bars"), so a prediction logged at the bar close may not be what
the same code says today. (2) The code drifts: a helper the signal imports is edited, the registered hash still
names the old file, and nothing notices. forward-score blocks backdating and reproduce-before-rejudge compares a
saved receipt's numbers; neither re-runs the signal over the logged asofs and diffs prediction by prediction. This
does. A time loop must close on itself: the run of today must regenerate the past it already wrote down.

## Procedure
1. Re-run the frozen signal code (the registered version, not the working copy) over the asofs the ledger holds;
   write its output as JSONL rows in the same shape (`signal`, `asof`, `target`, `value`).
2. Run the tool with the ledger and the regenerated file; pass `--code` and `--code-hash` to re-hash the frozen
   file (CRLF-insensitive) against the hash in its registration.
3. Read the verdict:
   - SELF-CONSISTENT: every logged prediction regenerates, no holes - the record can be scored.
   - FEED-REVISION SUSPECTED: only the newest `--recent` asofs drift - the feed changed bars after the fact; score
     on the logged values and note the revision rate (feed-revision-rate, built in the same wave, measures it).
   - CODE-OR-DATA DRIFT: old asofs drift too - stop scoring; find what changed.
   - CODE CHANGED: the frozen file no longer hashes to its registration.
   - INCOMPLETE: logged rows not regenerated (MISSING) or regenerated asofs with no logged row (UNLOGGED holes).
4. Exit 0 only on SELF-CONSISTENT; 1 otherwise; 2 refused (duplicate key, empty ledger, bad JSON).

## Tool
```
python time_loop.py forward.jsonl regen.jsonl [--signal S] [--tol 1e-9] [--recent 3] [--code sig.py --code-hash sha256:...] [--json]
  time-loop: FEED-REVISION SUSPECTED
    match 6  drift 1 (recent 1, older 0)  missing 0  unlogged 0  future-ignored 0
    recent asofs = newest 2: [6, 7]
    DRIFT    ['s', 7, 'BTC']  logged=0.7 regen=1.2
python time_loop.py --selftest     # 13 PASS lines, SELFTEST OK
```
Rows of other kinds (register, score) are skipped; a row with no `kind` counts as a prediction. Numeric asofs are
ordered as numbers, ISO strings as text. Read-only.

## Proof
Selftest 13/13. Planted 7, caught 7 (tolerance zeroed, old-drift branch removed, UNLOGGED check removed, duplicate
refusal removed, CRLF normalisation removed, recent window taken from the oldest end, numeric asofs sorted as text -
the last one survived the first selftest and earned the "10 is newer than 9" case).

## Provenance
skill-foundry dry run 2026-10-16: `time-loop-self-consistency: PASSES ALL GATES (dry run - nothing created)` (top
finder hit replay-recorder norm 0.24). [REAL: unbuilt/CATALOG_JUDGED.md row 62; CROSS_POLLINATION_SKILLS_2026-10-13.md #59]

Pairs with forward-score (the ledger format), reproduce-before-rejudge, forward-pipeline, promise-ledger.
