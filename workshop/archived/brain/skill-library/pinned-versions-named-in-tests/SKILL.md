---
name: pinned-versions-named-in-tests
description: Lists which pinned packages in the environment baseline are also named in the test file, so a change that should leave results unchanged can be checked. Use this whenever the baseline is rebuilt or a test run differs.
---

# pinned-versions-named-in-tests

1. Read seq, hash and time_utc in shared/env_baseline.chain.jsonl.
2. Run `python -c "import json;b=json.loads(open('shared/env_baseline.chain.jsonl').readline())['body']['specs'];t=open('tv-tests/tests.json').read().lower();print([k for k in b if k.lower() in t])"`.
3. For each printed package, name the test that must react if its version moves.
4. Report the unprinted count as the part a swap leaves unchanged.

Born from: market-fire. Lens: Noether. Parents: brittle-test-audit, container-image-instances.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
