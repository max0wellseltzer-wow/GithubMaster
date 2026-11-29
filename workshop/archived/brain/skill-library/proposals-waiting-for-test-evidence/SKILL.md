---
name: proposals-waiting-for-test-evidence
description: Treats each proposal as a seed in a waiting room and the test file as the party forced to answer it, counting which proposals have any test behind them. Use this whenever a proposal is about to be promoted.
---

# proposals-waiting-for-test-evidence

1. Run `grep -c -i "evidence" SPEC_PROPOSALS.md; python -c "import json;d=json.load(open('tv-tests/tests.json'));print(type(d).__name__,len(d))"`.
2. List headings with `grep -n "^#" SPEC_PROPOSALS.md | head -40`.
3. Search tests.json for each heading's key words and mark it waiting or covered.
4. Report covered over total as counts.

Born from: market-fire. Lens: Synectics. Parents: forced-party-process-trace, supernova-seed-priors.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
