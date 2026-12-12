---
name: tests-json-search-open-stress
description: Use this whenever tv-tests/tests.json is trusted as a whole. It searches real names, greps Max's own files, and stresses the assumption the tests share.
---

# tests-json-search-open-stress

1. Run `python -c "import json;d=json.load(open('tv-tests/tests.json'));print(type(d).__name__,len(d),list(d)[:5])"` to see the top-level shape.
2. Pick three real names from it and grep them across Max's own files, reporting hits and misses.
3. State the assumption all three share, then one observation that would prove it false.

Born from: register. Lens: Popper. Parents: own-writes-guard, skill-maestro.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
