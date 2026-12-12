---
name: parallel-copy-token-check
description: Pulls numbers, D-codes and ranges from each instruction in shared/readbacks.chain.jsonl and flags those absent or altered in its reading. Use this whenever a restated task may have lost an exact detail.
---

# parallel-copy-token-check

1. Run `python -I -c "import json,re;P=r'D\d+|M\d+(?:-M\d+)?|\d+';[print(i+1,sorted(set(re.findall(P,b['instruction']))-set(re.findall(P,b['reading'])))) for i,b in enumerate(json.loads(l)['body'] for l in open('shared/readbacks.chain.jsonl'))]"`. It prints, per line, the instruction tokens missing from the reading.
2. Count kept, changed and dropped tokens per row.
3. Print the dropped ones with the row number. Also print tokens only in the reading (D66 in row 13) as added detail.
4. Treat a row with all tokens kept as agreeing in this one narrow test only.

Born from: mechanism-card. Lens: pilot. Parents: exec-daybook, restart-supersede-chain.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
