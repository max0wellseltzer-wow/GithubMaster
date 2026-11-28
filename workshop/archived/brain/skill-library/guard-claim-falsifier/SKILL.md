---
name: guard-claim-falsifier
description: Turns each D-numbered decision in tv-guard/progress.txt into a falsifying observation and a shuffled surrogate check. Use this whenever a guard claim is about to be trusted on the strength of a pattern.
---

# guard-claim-falsifier

1. Run `grep -o 'D[0-9][0-9]*: [^.;]*' tv-guard/progress.txt | head -n 20` to list the claims.
2. For each, write one observation that would show it false. For D191, that is a fuzz run that never reaches place_real_order.
3. Build a surrogate by shuffling the inputs the claim leans on. A claim that still holds on the shuffle is rejected as a pattern.
4. Report in the reply and never edit tv-guard files.

Born from: register. Lens: Popper. Parents: guard-claim-pramana-table, mimicry-trust-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
