---
name: bus-gate-claim-crucible
description: Use this whenever a factory.gate line in shared/bus.chain.jsonl is cited as clean, to run the crucible against it and a tv-shapes line.
---

# bus-gate-claim-crucible

1. Quote the claim with `tail -n 1 shared/bus.chain.jsonl | cut -c1-200`. Quote one tv-shapes line with head -n 1 tv-shapes/progress.txt.
2. Count gates listing problems with `grep '"topic":"factory.gate"' shared/bus.chain.jsonl | grep -vc '"problems":\[\]'`.
3. Zero keeps the claim, some restricts it to clean heads, all discards it. Grade S1. A null counts as full success.
4. Test the quoted head with `git -C tv-shapes log --oneline | grep -c abcaf026`.

Born from: crucible. Lens: Vaisheshika. Parents: bus-proof-gap-rank, bus-chain-population-count.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
