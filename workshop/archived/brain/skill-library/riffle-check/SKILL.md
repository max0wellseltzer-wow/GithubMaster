---
name: riffle-check
description: Verify that a merged append-only file is an honest riffle of its sources - every source's lines appear in the merged file in their original order (Gilbreath's riffle invariant), nothing is DROPPED, nothing REORDERED, nothing INVENTED (new lines or extra copies), a shared base counted once - with the number of cuts between sources when lines are unique, and an optional JSON --key to compare one field. Use this whenever a union-merge, rebase, cherry-pick or hand resolution touched progress.txt, errata.md, tests.json, MAX_PROMPTS, DECISIONS or any ledger, after precommit-bundle runs, or when Max asks whether a merge lost or reshuffled entries. Pairs with precommit-bundle and chain-fork-guard.
---
# riffle-check

## Pitch [IMAGINED]
Card magicians lean on the Gilbreath principle: one riffle shuffle interleaves two packets but never changes the
order inside either packet, so certain properties survive the shuffle. An honest merge of two append-only files is
exactly one riffle. If the merged file breaks a packet's order, drops a card or shows a card that was never in
either packet, the "shuffle" was not a riffle - the merge edited history.

## Mechanism [REAL]
For each source, a greedy subsequence walk through the merged file (each merged line serves one source line);
a failure is REORDERED when the merged file holds enough copies of the line, else DROPPED. INVENTED = merged
multiset minus, per line, the largest count any source holds (so a common base present in every source counts
once). Cuts = source switches along the merged order. Closest live skill: precommit-bundle PERFORMS the
union merge (and refuses chains); nothing checks a merge result afterwards. chain-fork-guard classifies forks
before a merge.

## Procedure
1. Keep the two (or more) source versions: `git show ORIG_HEAD:progress.txt > ours.txt`,
   `git show MERGE_HEAD:progress.txt > theirs.txt` (into your scratchpad).
2. `python riffle_check.py progress.txt ours.txt theirs.txt` (add the merge-base version as a source too if you
   like - shared lines count once).
3. BROKEN: the listed line is the evidence; undo the merge resolution before landing.

## Tool
```
python riffle_check.py MERGED SOURCE1 SOURCE2 [...] [--key id] [--ignore-blank] [--json]
  VALID RIFFLE: 5 merged lines from 2 source(s), 4 cut(s), 0 problem(s)
  BROKEN: 2 merged lines from 2 source(s), 0 cut(s), 2 problem(s)
    DROPPED (t.jsonl line 1): {"id":2,"t":"b"}
    INVENTED x1: {"id":2,"t":"b-edited"}
python riffle_check.py --selftest      # 13 PASS lines
```
Exit 0 VALID RIFFLE, 1 BROKEN, 2 bad input. CR is stripped before comparing. Read-only.

## Proof
Round 1 planted 10, caught 7 (one merged line serving two source copies, a duplicated base line hidden by summed
counts, CRLF untested) - 3 tests added; round 2 planted 10, caught 10.

## Provenance
skill-foundry dry run 2026-10-16: `riffle-check: PASSES ALL GATES (dry run - nothing created)` (top finder hit
source-labels norm 0.21). metaphor.py on the reduced mechanism: BUILD.

Pairs with precommit-bundle, chain-fork-guard, superposition, decision-renumber.
