---
name: mutation-chain-package-cross
description: Prints one line per mutation sweep row and crosses them by package to find count collisions. Use this whenever mutation sweep numbers are compared across packages or runs.
---

# mutation-chain-package-cross

1. Run `python -c "import json;[print(r['seq'],r['body'].get('package'),r['body'].get('caught'),r['body'].get('planted'),len(r['body'].get('survivors',[]))) for r in map(json.loads,open('shared/mutation.chain.jsonl'))]"`.
2. Substitute: compare rows sharing a package. Differing caught and planted counts are collisions to card.
3. Reverse: planted minus caught minus survivors should be zero. A gap is a lead.
4. Remove: note rows with no survivors list.
5. Write at most six leads and change nothing.

Born from: register. Lens: SCAMPER. Parents: mutation-survivor-recurrence, mutation-niche-grid.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
