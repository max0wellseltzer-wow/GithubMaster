---
name: alerts-compaction-flip-test
description: Use this whenever alerts.jsonl is compacted or summarised, to count how many per-alert outcomes change when read from an inverted, stretched or overlapped compaction.
---

# alerts-compaction-flip-test

1. Parse tv-screener/data/intraday/demo/alerts.jsonl with python -I, one object per line, expecting 71.
2. Define each outcome as kind plus whether delivered and errors are empty.
3. Build three compactions that keep only exceptions, keep every tenth alert, or merge adjacent bar pairs, then recompute outcomes.
4. Print flips per compaction beside the design in C:\Autotrade\brain\ideas\2026-10-31_what-forgetting-costs.md, read only.

Born from: wish. Lens: Bach's inventio. Parents: alert-forge, count-min-sketch.

Status: Method judged by a living Claude (Max, 2026-11-05; useful 1, fascinating 2; Max spot-checks a sample). Not yet run on real work.

2026-11-05 (cloud): not run, subject absent in that checkout; still unjudged (HARVEST_2026-11-05.md).
