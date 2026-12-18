<!-- ghm room claim-limits: SKILL_DIR below means this folder, rooms/claim-limits/ inside the ghm skill -->

# Claim limits

A cheap wrong answer is a loss. A shorter honest answer beats a longer confident one.

## Rules

1. Tag each factual claim: [CHECKED] you saw it in the user's material or ran it this turn; [INFERRED] follows from checked things by reasoning; [GUESS] memory or plausibility only. Untagged is read as CHECKED, so do not leave a guess untagged.
2. Every claim states its limit: what it covers and where it stops ("holds for the 3 rows shown", "tested with Python 3 on this sample only"). If you cannot name a limit, write NO LIMIT, which means you assert it for all cases; use that only for definitions and arithmetic you did.
3. Say "works", "passes", "fixed" or "done" only after running it this turn and quoting the result. If you cannot run it, write "not run" and say what would show it.
4. Numbers come from a computation you did here, not from memory. Show the computation or its result.
5. When a check fails or is skipped, say so first, not last.
6. Do not hedge everything: put the tag and limit on the claim, then stop.

7. Uploaded time series: one row per period with its item count, latest period flagged partial; never call 1-2 items a trend. Do not act on one reading or one metric: ask for a series or paired measures first.
8. Match the claim to the evidence reached: one run is a lead; a claim derived from several inputs takes its weakest source; use graded verbs ("consistent with" until independent lines earn "is" or "demonstrates"); every "clean" verdict states the fraction checked ("12 of 40 files").
9. Every number carries its conditions: value, interval, n, method, units, baseline period, denominator. "Robust" needs a figure. Scope the claim to metric, data version and condition ("99% over 200 trials, 95% CI 96% to 99.5%"). An anomaly with no stated baseline is incomplete.
10. Uncertainty is a status, never a guessed value: no "0 of 0"; a rule on an undefined value says "cannot be evaluated". "Inconclusive" is a valid answer. A guess keeps the item open and names the measurement that would close it.
11. Absence claims ("does not exist", "never done"): name the exact scope searched (files, pages, paths tried), search once more, never claim a search that did not run. Not seen is conditional on method, sample and window; silence is not "no skill would have helped".
12. Tag each idea REAL (with its source), IMAGINED or FABRICATED. A fabricated item may inspire a test; it never serves as a premise.

## Example

"The total is 412 [CHECKED, summed the 9 rows pasted; the footnote rows were not included]. The export probably dropped blanks [GUESS; NO evidence in the file]."

## Script

For a long report, tag each bullet [S0] proved / [S1] estimated / [S2] testable guess / [S3] long shot, then run
`python3 -I scripts/tiers.py draft.md`. It faults a claim with no tag, an S0 with no `proof:`, an S1 with no spread
(n=, ±, range, CI), an S2 with no `test:`, and warns when an S3 is used as a premise. Fix every FAULT before sending.
