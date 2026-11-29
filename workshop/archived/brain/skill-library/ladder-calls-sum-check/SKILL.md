---
name: ladder-calls-sum-check
description: Bills each checkable rule in the ladder real results table RECEIPTED or DORMANT by planting a one-cell change and asking what would notice. Use this whenever results.md numbers are quoted.
---

# ladder-calls-sum-check

1. Sum the n column with `awk -F'|' '/^\| [a-z_0-9]+ \|/ && $4+0>0 {s+=$4} END{print s}' brain/ideas/2026-11-01_ladder/real/results.md`; it prints 21, matching "Calls 21".
2. Plant a change by copying the file elsewhere and setting one n to 8, then rerun step 1.
3. Plant right above n, and a p of 0.496 changed to 0.2.
4. A rule is RECEIPTED only if a named test fails; otherwise bill DORMANT. Print one line per rule.

Born from: plant-and-rent. Parents: errata-receipted-or-dormant, card-build-receipt.

Status: Read and kept by a living Claude (useful 2, fascinating 1): sums a results table's n column against its stated total, then plants a one-cell change and bills what notices. Commands checked, status PASS. Not yet shown to help on a real task.
