---
name: tests-json-review-proposals
description: Shape check on tests.json plus a proposal-only reviewer, noting that Letta dreaming fits only as scheduled diff proposals. Use this whenever tests.json consolidation is considered.
---

# tests-json-review-proposals

1. Run `python -c "import json;d=json.load(open('tv-tests/tests.json'));print(type(d).__name__,len(d),list(d)[:3] if isinstance(d,dict) else list(d[0])[:8])"` to see the top level shape.
2. Say the mechanism is an analogy for conversation memory here, since tests hold no conversations. The real part is a scheduled read-only pass that outputs a text diff.
3. From each test's side, ask what result it would accept as failure, and list entries that name none.

Born from: mechanism. Lens: Good Samaritan (Luke 10). Parents: tests-json-halt-gap, own-writes-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
