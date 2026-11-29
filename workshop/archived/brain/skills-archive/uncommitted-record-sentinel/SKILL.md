---
name: uncommitted-record-sentinel
description: For every tracked or untracked append-only record in a git repo (default *.jsonl), compare the lines on DISK with the lines at HEAD or any ref, CRLF-insensitive, and label each SAME, AHEAD +N (records that exist only on this machine), BEHIND -N, DIVERGED at line L (disk is not a prefix-extension of the ref - append-only was broken), NEW, UNTRACKED (no git copy anywhere) or MISSING. Use this whenever Max asks whether the chains are backed up or pushed, at session start or close, before a pull, reset, clone swap or landing into the live checkout, or when tree-status shows modified *.chain.jsonl files. Pairs with chain-fork-guard (merge-time forks) and tree-status.
---
# uncommitted-record-sentinel

## The problem
The live tools append to chains on disk and nobody commits them. Deep mine D (2026-10-16, top item 1) counted by
hand: `shared/writer.chain.jsonl` 409 lines on disk vs 141 on main, registry 680 vs 598, packets 87 vs 57, cadence
18 vs 16, and `bus.chain.jsonl` untracked - every line added after 10-12 existed only on this PC. chain-fork-guard
sees this only at merge time, comparing two branches; this sentinel is the standing status question "what record
lines would a lost disk take with it?".

## Procedure
1. `python record_sentinel.py <repo>` (add `--ref origin/main` to ask about the pushed copy, `--pattern` for
   other record kinds such as `"*.md"` or `"progress.txt"`).
2. AHEAD / UNTRACKED: those lines have no copy outside this machine - say so in the close-out and get them
   committed by whoever holds the pen (or backed up; see backup-witness).
3. DIVERGED: stop. An append-only record was rewritten on one side; run chain-fork-guard before any merge or pull.
4. BEHIND / MISSING: lines or files vanished from disk; find out why before anything else writes.

## Tool
```
python record_sentinel.py C:\Autotrade [--ref HEAD] [--pattern "*.jsonl"] [--json]
  AHEAD     shared/writer.chain.jsonl  disk 410 / HEAD 141  +269 lines not in HEAD
  UNTRACKED shared/bus.chain.jsonl  disk 1 / HEAD 0  1 lines, no git copy
  35 record files; SAME 16, AHEAD 4, UNTRACKED 9, MISSING 6
python record_sentinel.py --selftest      # 15 PASS lines (throwaway git repo; needs git on PATH)
```
Exit 0 all SAME, 1 something not SAME, 3 any DIVERGED, 2 bad input. Read-only: only `git ls-tree`, `ls-files`,
`show`, `rev-parse`.

## Real run (2026-10-16, read-only, C:\Autotrade vs HEAD)
AHEAD writer 410/141 (+269), registry 680/598 (+82), packets 87/57 (+30), cadence 18/16 (+2); UNTRACKED
bus.chain.jsonl, data/nightly/NIGHTLY_LOG.jsonl (41 lines), data/forward/screen_picks.jsonl (8); 6 MISSING +
6 UNTRACKED under ideas/ (the algo-lab results moved to ideas/ingested/, uncommitted). It reproduces deep mine D's
hand count (writer has grown one line since).

## Proof
Selftest 15/15. Planted 10, caught 9; the miss (dropping the `rev-parse --verify` line) is an equivalent mutant -
`git ls-tree` refuses the bad ref anyway; the line stays only for a clearer refusal.

## Provenance
skill-foundry dry run 2026-10-16: `uncommitted-record-sentinel: PASSES ALL GATES (dry run - nothing created)` (top
finder hit chain-fork-guard norm 0.25). Source [REAL: deep mine D top item 1].

Pairs with chain-fork-guard, tree-status, backup-witness, precommit-bundle.
