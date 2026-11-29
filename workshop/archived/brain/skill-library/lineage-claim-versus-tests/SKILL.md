---
name: lineage-claim-versus-tests
description: Takes the silent assumption in brain/_lineage.md that the brain sits beside Autotrade, and checks whether tv-tests/tests.json watches that boundary at all. Use this whenever a separation claim needs a test that would notice it breaking.
---

# lineage-claim-versus-tests

1. Run `grep -n -i -E "brain|autotrade" brain/_lineage.md tv-tests/tests.json | cut -c1-150 | head -n 20`.
2. Print the lineage line that states the assumption next to any test line mentioning brain. If no test line appears, report that nobody sees the boundary.
3. Name who would act if the missing feedback reached them, and what they would change.
4. Report only. Do not edit tests or lineage.

Born from: counterweight. Lens: Meadows on information flows. Parents: tests-json-registrar, lineage-outside-parent.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
