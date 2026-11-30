---
name: claim-survival-span
description: Use this whenever a landed-code survival price is asked of shared/certificates.chain.jsonl. It holds claims, not code, so this measures only whether a claim text repeats unchanged across rows and how many days they span.
---

# claim-survival-span

1. Run `python -c "import json;r=[json.loads(l) for l in open('shared/certificates.chain.jsonl')];print(len(r),len({x['body'].get('claim') for x in r}),r[0]['time_utc'],r[-1]['time_utc'])"`.
2. Read rows, distinct claims, first and last time. One distinct claim over three rows is a faithful copy.
3. If the span is under 7 days, say a 7 day price cannot be computed here and name the missing code records.
4. Report only.

Born from: empty-job. Lens: Sutta oral transmission. Parents: chain-query, repeated-candidate-groups.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
