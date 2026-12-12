---
name: anchor-count-crucible
description: Tests whether the newest anchor's entry count for the seals chain matches the chain on disk, with a stranger's reading of tv-shapes alongside. Use this whenever an anchor is trusted.
---

# anchor-count-crucible

1. Claim A comes from `head -c 300 shared/anchors.chain.jsonl`. Claim B comes from `head -3 tv-shapes/progress.txt`. Quote them.
2. Run `python -c "import json;a=[json.loads(l) for l in open('shared/anchors.chain.jsonl')];e=a[-1]['body']['chains']['data/forward/seals.chain.jsonl']['entries'];print(e,sum(1 for _ in open('data/forward/seals.chain.jsonl')))"`.
3. Equal keeps the claim, more lines than anchored restricts it to the anchor time, fewer discards it. Grade S0-S3. A null result is a full success.
4. Run `ls -A tv-shapes` and write what a newcomer infers from names alone.

Born from: crucible. Lens: Beginner's mind (Suzuki). Parents: matched-filter, chain-query.

Status: Method judged by two blind Sonnet judges (useful 2, 3; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

Run on real work 2026-11-05 (cloud): seals 68 anchored, 68 on disk, claim kept at S2; tv-shapes half not run (HARVEST_2026-11-05.md).
