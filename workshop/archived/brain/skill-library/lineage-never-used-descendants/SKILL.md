---
name: lineage-never-used-descendants
description: List ledger skills with no use in the transcripts, grouped by operator and parent. Use this whenever the question is which creation routes yield skills nobody calls.
---

# lineage-never-used-descendants

1. Count ledger skills per operator with `python -I -c "import json,collections as c;print(c.Counter(json.loads(l)['operator'] for l in open('skill-library/lineage-ledger/LINEAGE.jsonl',encoding='utf-8')).most_common())"`.
2. For each skill name, count Skill calls or typed slash names with transcript-grep.
3. Group the zero-use skills by operator and by each name in the parents list.
4. State the transcript window's first and last dates, and report only rates.

Born from: round-one. Lens: pilot. Parents: skill-maestro, lineage-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
