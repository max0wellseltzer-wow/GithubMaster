---
name: packet-input-first-seen
description: Use this whenever you read shared/packets.chain.jsonl. Its 87 rows hash named inputs, and the last row appears to carry SPEC_PROPOSALS.md that the first lacks, so the input set may have grown along the chain.
---

# packet-input-first-seen

1. For the plain sense run `python -c "import json;s={};[s.setdefault(k,i) for i,l in enumerate(open('shared/packets.chain.jsonl')) for k in json.loads(l)['body'].get('inputs',{})];print(s)"`.
2. For the hint, read the row index where each input name first appears.
3. Applied, list rows before each late arrival as built without it.
4. Hidden, report names present in row 0 but absent from the last row.

Born from: birth-by-use. Lens: PaRDeS. Parents: chain-query, packet-input-catalysis.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
