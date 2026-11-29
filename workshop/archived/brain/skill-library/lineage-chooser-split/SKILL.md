---
name: lineage-chooser-split
description: Compare skills chosen by Max with those chosen by Claude, and ask whether the two groups differ in later use. Use this whenever the chooser field is read as a quality signal.
---

# lineage-chooser-split

1. Count the groups with `python -I -c "import json,collections;print(collections.Counter(json.loads(l)['operator'] for l in open('skill-library/lineage-ledger/LINEAGE.jsonl',encoding='utf-8')).most_common(12))"`. It reads the operator field, which names who proposed and who approved.
2. Compute use rates per operator group from transcripts, reading only.
3. Print both rates, the group sizes and the overlap of a bootstrap range.
4. If a group is small, report OPEN; the chooser is not blind.

Born from: round-one. Lens: pilot. Parents: skill-maestro, fill-quality.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 2, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
