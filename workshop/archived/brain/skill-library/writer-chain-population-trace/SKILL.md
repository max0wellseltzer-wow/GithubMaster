---
name: writer-chain-population-trace
description: Use this whenever the writer chain needs its claim and release rows traced as a population, to find which claims never closed, which labels recur across hosts, and whether PLAN.md names those labels.
---

# writer-chain-population-trace

1. Count rows and kinds in shared/writer.chain.jsonl: `python -c "import json,collections; rows=[json.loads(l) for l in open('shared/writer.chain.jsonl',encoding='utf-8')]; print(len(rows), collections.Counter(r['kind'] for r in rows).most_common())"`
2. A claim whose seq is never named by a later released_seq is open, so count the open claims.
3. A label under more than one host is a recombined lineage. List those labels.
4. Read each row through four fields, body, kind, label, and hash with prev, and record what each holds before judging the row. Count how many recombined labels appear in plans/PLAN.md.

Born from: evo. Lens: Satipatthana. Parents: chain-query, writer-pen.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
