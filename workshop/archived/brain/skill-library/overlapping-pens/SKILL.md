---
name: overlapping-pens
description: Finds times when two claims were open at once in shared/writer.chain.jsonl and names both by short hash and label. Use this whenever you need to know which sessions worked in parallel.
---

# overlapping-pens

1. With python -I build an interval for each matched CLAIM and RELEASE pair in shared/writer.chain.jsonl (released_seq to claim seq).
2. Sweep by time and print every moment where two or more intervals overlap, with each claim's first 8 hash characters, label, host and pid.
3. Count overlaps per day; 2026-10-26 had the most rows (114) and is the first place to look.
4. Show unmatched claims as open to the end of the file, marked as such.

Born from: empty-regions. Lens: pilot. Parents: chain-query, chain-fork-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.
