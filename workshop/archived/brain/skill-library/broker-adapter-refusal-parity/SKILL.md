---
name: broker-adapter-refusal-parity
description: Compares how each broker adapter in tv-exec refuses the same bad order, since paper and live must refuse alike. Use this whenever a new adapter is added.
---

# broker-adapter-refusal-parity

1. List the adapters and their refusal paths with `grep -nE "^class |refus|reject|raise " tv-exec/exec/brokers.py`, which prints each adapter and where it refuses.
2. Feed the same bad orders (zero size, over cap, unknown asset) to each paper adapter only.
3. Compare the refusal codes that the grep output shows for each adapter.
4. Never call a live adapter. List every difference in refusal for Max.

Parents: paper-only (hard safety boundary for money code) x paper-live-drift (decision by decision) x VERIFY-second-independent-route

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
