---
name: reading-added-words
description: For each row in shared/readbacks.chain.jsonl lists the words in the reading that were not in the instruction, to show where understanding added scope. Use this whenever you audit a readback against what Max said.
---

# reading-added-words

1. Run `python -I -c "import json;[print(i+1,round(len(b['reading'])/max(1,len(b['instruction'])),1),sorted(set(b['reading'].lower().split())-set(b['instruction'].lower().split()))[:15]) for i,b in enumerate(json.loads(l)['body'] for l in open('shared/readbacks.chain.jsonl'))]"`. It prints, for each of the 16 rows, the length ratio and the first fifteen reading words the instruction lacks.
2. Row 9 goes 29 characters to 444.
3. Rank rows by ratio and by share of new words.
4. For the top three, quote the instruction beside the reading so Max can judge. Do not edit either text.

Born from: lens-verbalized. Lens: pilot. Parents: already-answered-in-readbacks, consent-scope.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
