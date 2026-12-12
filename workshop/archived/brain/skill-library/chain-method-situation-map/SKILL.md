---
name: chain-method-situation-map
description: Streams tv-guard/data/session.chain.jsonl and gives each event and version group a pass-through rate with its count and a Cynefin label. Use this whenever a rate for a guard method is about to be quoted.
---

# chain-method-situation-map

1. Run a script kept outside tv-guard with python -I that streams tv-guard/data/session.chain.jsonl line by line, never loading all 33 MB.
2. Check seq rises by 1 and each prev equals the prior hash. Report the first break, which makes the file chaotic.
3. Group by body.event and body.claude_version and compute the share with exit_code 0, always with n.
4. Label groups clear when one exit code holds with n of 30 or more, complicated when secret_rule explains the split, and complex when one secret_rule gives both codes.

Born from: operation. Lens: Cynefin. Parents: guard-log-holes, chain-query.

Status: Method judged by two blind Sonnet judges (useful 3, 2; fascinating 2, 2). Not yet run on real work.
