---
name: anti-plan-inversion-record
description: Use this whenever a document inverts a list of commitments, to test the inversion as a one-to-one map and report how many records stand behind each pair.
---

# anti-plan-inversion-record

1. Run `grep -o '^| \[AS\.[0-9]*\] | C[0-9]*' ANTI_PLAN.md | sed 's/[^0-9 ]//g' | awk '{if ($1!=$2) b++} END{print NR" rows, "b+0" mismatched"}'`.
2. State the claim: inversion pairs [AS.n] with Cn once each, so applying it twice returns the original.
3. Falsifier: any tag used twice, any Cn missing, or any mismatch.
4. Count records per pair: one table row each. Note that [AP.SHAPE.4] and [AP.SHAPE.5] appear twice.

Born from: register. Parents: errata-class-anti-plan, forgery-plan.

Status: Read and kept by a living Claude (useful 2, fascinating 1): tests the anti-plan's inversion as a one-to-one map and finds two tags used twice. Commands checked, status PASS. Not yet shown to help on a real task.
