---
name: blink-comparator
description: Flip between two versions of a report, receipt, README, memory file or brief the way astronomers blinked two photographic plates to find what moved - every sentence with a number becomes a claim keyed by its template (numbers masked, parenthetical asides ignored), claims are paired exactly then fuzzily, and each moved number is SILENT-CHANGE (changed with no word) or NOTED-CHANGE (the sentence or an errata/changelog section in the new version says revised, corrected, previously or names the number), plus VANISHED claims and NEW ones. Use this whenever a results file, receipt or report is rewritten, merged or regenerated, when Max asks "what changed between these versions?", "did any number quietly move?", "why does the README say something else now?", and before re-publishing a corrected result. Pairs with numbers-pass and fugue-verifier.
---
# blink-comparator

## The pitch [IMAGINED]
Clyde Tombaugh found Pluto in 1930 with a blink comparator: two plates of the same sky shown alternately, so the
one dot that moved jumps while thousands of stars stay still. A rewritten report is the same sky photographed
twice. Most sentences stay put; the dangerous one is the number that moved and nobody wrote down why.

## The mechanism [REAL]
Sentence split, number extraction (thousands separators and % kept, numbers inside parentheses left out of the
comparison so "(was 12%)" notes do not count as claims), a template per claim, exact-template pairing then difflib
ratio pairing at `--fuzz`, and a correction-note test on the new sentence and on any lines under a heading like
Errata / Changelog / Corrections. Closest live skills: fugue-verifier compares two runs' key=value outputs, numbers-pass
checks one text's numbers against receipts, and edit-distance and diff-patch diff text line by line - none of them
pairs prose claims across versions and asks whether the change was acknowledged. Why it matters here: the
workspace's own records are rewritten by several sessions (memory files, open-queue pointer, READMEs, receipts),
and errata files exist precisely because numbers moved [REAL: tv-core/errata.md E8, E10 record changed counts].

## Procedure
1. Get both versions (git show REF:path > old.md, or the backup copy).
2. `python blink.py old.md new.md`. SILENT-CHANGE lines are the finding: each needs a note or a revert.
3. VANISHED claims: check the number was withdrawn on purpose (and say so) rather than lost in a merge.
4. Use `--show-new` to list new numeric claims that then need their own receipts (numbers-pass).

## The tool
```
python blink.py v1.md v2.md        # real output on the selftest's two versions
SILENT-CHANGE  old L2 / new L2  0.57 -> 0.61  | The forward hit rate is 0.61 on 140 calls.
NOTED-CHANGE   old L3 / new L3  0.82 -> 0.79  | Sharpe 0.79 over 2 years (revised after the fee fix).
NOTED-CHANGE   old L4 / new L4  12% -> 14%  | Max drawdown was 14% in March.
VANISHED       L5  | We tested 30 variants.
SILENT-CHANGE 1  NOTED-CHANGE 2  VANISHED 1  NEW 2
python blink.py --selftest
```
Exit 1 when any SILENT-CHANGE is found. "1,204" equals "1204"; CRLF and LF versions compare the same.

## Proof
Selftest 12/12: a silent move, a move noted in the sentence, a move noted only in an Errata section, a vanished
claim, a thousands separator that is not a change, a new claim, the changed pair's values, "was 14%" inside a claim
is not a note, a "(was 12%)" aside is, fuzzy pairing of a lightly edited sentence, strict fuzz splits it, CRLF vs LF.
Planted 6, caught 6 (separator kept, errata sections ignored, fuzzy pairing off, notes ignored, asides kept in the
template, NEW claims dropped).

## Pairs with
numbers-pass, fugue-verifier, reproduce-before-rejudge, riffle-check (ledger merges), receipt-vault, edit-distance.

## Provenance
- skill-foundry dry run 2026-10-16: `blink-comparator: PASSES ALL GATES` (finder top hit fugue-verifier norm 0.25 vs 0.6; metaphor BUILD; no collision).
- OUT THERE extra (astronomy plate comparison), built for the N2 claims group.
