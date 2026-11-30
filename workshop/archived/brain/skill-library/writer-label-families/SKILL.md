---
name: writer-label-families
description: Groups writer labels such as session names and tasks into families and shows how the pen's work moved between them. Use this whenever Max wants a picture of what the writer chain says the sessions were doing.
---

# writer-label-families

1. Print the top label families with `python -I -c "import json,re,collections as c;n=c.Counter(' '.join(re.sub(r'[0-9]+',' ',json.loads(l)['body'].get('label','')).split()[:4]) for l in open('shared/writer.chain.jsonl',encoding='utf-8'));[print(v,k) for k,v in n.most_common(40)]"`.
2. Union families that share their first four words.
3. Tag each family OBJECT or META.
4. Report the ratio and say if it is under 1:4; show the choice rather than redirecting.

Born from: round-one. Lens: pilot. Parents: chain-query, check-under-concurrent-writers.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
