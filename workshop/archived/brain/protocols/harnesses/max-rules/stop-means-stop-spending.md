---
name: Stop Means Stop Spending
purpose: max-rules
when: When Max says \you do not need to do X / do not do so\, he means stop spending effort and talk on X, not delete X from…
source: C:/Autotrade/claude_components/memory/stop-means-stop-spending.md
---
---
name: stop-means-stop-spending
description: "When Max says \"you do not need to do X / do not do so\", he means stop spending effort and talk on X, not delete X from the code"
metadata:
  node_type: memory
  type: feedback
  originSessionId: e4e41a0f-42a7-4e30-a0b2-d3b2eda5ee8f
  modified: 2026-10-11T05:20:05.520Z
---

On 2026-10-11 Max said "no you do not need to do a luck test grouped by week Do not do so", and I deleted the
week-clustered test from experiments/stock_scan.py. He corrected me: "why did you remove the test from the scanner
completly? I just need you to stop wasting tokens on them". The test was restored (revert d6b0dd7).

**Why:** Max's "don't do X" is about my effort and attention: running it, reporting it, discussing it. It is not an
order to destroy working code that he or other sessions may still use.
**How to apply:** when Max says to stop doing something, stop running it, mentioning it or reporting it. Don't
remove the code unless he says remove, delete or rip out. If unsure, leave it in place and stop spending on it.
