---
name: recorded-output-survival
description: Checks that every output path named in shared/registry.chain.jsonl still exists and that rows with output hashes still point at something. Use this whenever you rely on an old registry run being reproducible.
---

# recorded-output-survival

1. Count rows with a non-empty body.outputs (2539 of 3333) and non-empty output_sha256.
2. Test each output path against the repo root: `python -I -c "import json,os;R=[json.loads(l)['body'] for l in open('shared/registry.chain.jsonl',encoding='utf-8')];O=[p for b in R for p in (b.get('outputs') or []) if isinstance(p,str)];m=[p for p in O if not os.path.exists(p)];print(sum(1 for b in R if b.get('outputs')),len(O),len(m),m[:20])"`. Then retry unresolved paths in the row's project folder.
3. Group missing paths by project and by month of time_utc, oldest first.
4. Give only the seq of the 1.75 MB kraken_ohlcvt_convert row.
5. Report the missing list. Delete nothing.

Born from: max-wish. Lens: pilot. Parents: prereg-everywhere, card-truth-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
