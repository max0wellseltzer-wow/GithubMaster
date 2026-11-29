---
name: deck-split-two-counts
description: Use this whenever two files describe the same deck of cards, to put their group counts side by side and stop at the first sum that fails to match.
---

# deck-split-two-counts

1. Run `grep -n -E "M01.*M22|39 market|C01.*C14" COLLECTED_INFORMATION_2026-10-07.md ideas/algo-lab-everything-in-order/algo-lab-everything-in-order/57_2026-10-07_0843_ACTIVATION_PACKET_ALGO_LAB_005.md`.
2. Write down the two splits: M22 + V22 + F22 + C14 against 39 market + 27 venture + 14 method. Both reach 80.
3. Compare groups: methods agree at 14, market 39 against M plus F 44, venture 27 against 22.
4. Stop there. Do not open the deck file; name it as the place to settle the five-card gap.

Born from: bounded-fascination. Parents: fugue-verifier, kruskal-count.

Status: Read and kept by a living Claude (useful 2, fascinating 1): two records of the same 80-card deck split it differently; stop at the first group sum that fails. Commands checked, status PASS. Not yet shown to help on a real task.
