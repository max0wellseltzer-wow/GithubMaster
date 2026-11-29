---
name: readbacks-silent-since
description: Counts how much work the other chains recorded after the last row of shared/readbacks.chain.jsonl, and which projects have no readback at all. Use this whenever you wonder if a readback is owed.
---

# readbacks-silent-since

1. With python -I read the last time_utc in shared/readbacks.chain.jsonl (16 rows, last 2026-10-09T08:00) and its set of project values (tv-core, tv-tests, tv-forward, tv-screener).
2. Count CLAIM rows in shared/writer.chain.jsonl and RUN rows in shared/registry.chain.jsonl after that time.
3. List registry projects with no readback at all (tv-harvest, tv-ledger, tv-lab, tv-guard and others).
4. Report counts only.

Born from: negative-space. Lens: pilot. Parents: skill-maestro, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.
