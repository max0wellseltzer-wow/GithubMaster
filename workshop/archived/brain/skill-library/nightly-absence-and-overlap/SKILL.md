---
name: nightly-absence-and-overlap
description: Lists step-days the bus never recorded and steps whose run windows overlap. Use this whenever nightly health is judged from shared/bus.chain.jsonl, which logs runs that happened but never one that failed to start.
---

# nightly-absence-and-overlap

1. Parse shared/bus.chain.jsonl with ConvertFrom-Json and collect each payload step and the date of payload at.
2. Invert it. For every step and every date from 2026-10-14 to 2026-10-31, list days with no record.
3. Compute start as at minus seconds and flag overlapping windows, such as a long update-bars run.
4. Separate dry_run true rows from real ones. Report counts only and append nothing to the bus.

Born from: negative-space. Lens: Bach's inventio. Parents: nightly-dry-run-share, registry-recorded-nothing.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 2, 2). Not yet run on real work.

Run on real work 2026-11-05 (cloud): 7 of 18 days silent on the bus, one real 7.4 s overlap; became GT536 (HARVEST_2026-11-05.md).
