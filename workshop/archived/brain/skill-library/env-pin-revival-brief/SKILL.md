---
name: env-pin-revival-brief
description: Use this whenever you ask whether the pinned environment baseline could be rebuilt by a reader seven generations on, treating dead pins as revivable.
---

# env-pin-revival-brief

1. Run `grep -o -E '"[A-Za-z0-9_.-]+":"[0-9]+\.[0-9][^"]*"' shared/env_baseline.chain.jsonl | wc -l` to count pinned specs.
2. Check whether the record names the interpreter version, platform or package index, and list each missing item.
3. For the three lowest versions, state how such a pin would die and whether this record could revive it.
4. Report only and change no pin.

Born from: register. Lens: Seventh generation (Haudenosaunee). Parents: baseline-autopsy-count, cold-reader-round.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
