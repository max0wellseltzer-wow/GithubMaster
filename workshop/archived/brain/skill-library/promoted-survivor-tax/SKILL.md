---
name: promoted-survivor-tax
description: Use this whenever a mutation sweep is cited as hardening, to list uncaught mutants per package and what tv-desk records about them.
---

# promoted-survivor-tax

1. Run `python -c "import json;[print(b.get('package'),b.get('planted'),b.get('caught')) for b in (json.loads(l)['body'] for l in open('shared/mutation.chain.jsonl')) if 'planted' in b]"`.
2. Subtract caught from planted per row. The largest gap is the unpaid cost.
3. Run `grep -c -i -E "mutat|surviv" tv-desk/progress.txt` to see whether tv-desk mentions paying it.
4. State the biggest gap and why work is not on it. Report only.

Born from: promotion-tax. Lens: Hamming. Parents: mutation-niche-grid, blast-radius-mutation.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
