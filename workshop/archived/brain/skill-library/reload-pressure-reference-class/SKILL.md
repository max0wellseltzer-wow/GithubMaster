---
name: reload-pressure-reference-class
description: Use this whenever a selection audit of reload pressure is proposed, to show contract sizes as a reference class and whether any contract records reload.
---

# reload-pressure-reference-class

1. Run `awk '/^#/{h=$0}/^\| /{n[h]++}END{for(k in n)print n[k],k}' CONTRACTS.md | sort -rn`.
2. Each row is a contract heading with its table row count.
3. Run `grep -n -i 'reload' CONTRACTS.md`; no hit means nothing is measured. Report only, since the file is generated.

Born from: operation. Lens: Superforecasters' outside view. Parents: reload-pressure-table, self-attacking-referee.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
