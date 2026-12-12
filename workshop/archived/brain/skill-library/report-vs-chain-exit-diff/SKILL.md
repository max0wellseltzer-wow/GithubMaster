---
name: report-vs-chain-exit-diff
description: Use this whenever a subagent report calls a screener tick fine, to diff it against chain exits with a failing returncode and an empty stderr_tail.
---

# report-vs-chain-exit-diff

1. Run `grep '"event":"tick_screener_exit"' tv-forward/data/forward.chain.jsonl | grep -v '"returncode":0' | grep -o '"run_id":"[^"]*"' | sort | uniq -c | tail -10`.
2. Run `grep -c '"event":"tick_screener_exit"' tv-forward/data/forward.chain.jsonl` for the total.
3. List every failing run_id that the report omits or calls clean.
4. Report only. Never touch the chain.

Born from: empty-job. Lens: Beginner's mind (Suzuki). Parents: vacuous-success-audit, native-verdict.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
