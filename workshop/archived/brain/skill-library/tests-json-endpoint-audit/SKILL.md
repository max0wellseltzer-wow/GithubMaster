---
name: tests-json-endpoint-audit
description: Use this whenever plans/tests.json is relied on, to see its shape from code and sort each test by whether it checks the final artifact or only a lower layer that an endpoint check would cover anyway.
---

# tests-json-endpoint-audit

1. Run `python -c "import json;d=json.load(open('plans/tests.json'));print(type(d).__name__,len(d))"` to print the top-level type and size.
2. The surprise is that 555 lines of checks sit as plain data, so nothing in the file shows who runs them. Find the runner and note its path.
3. For each test, mark whether it checks the end result or an intermediate step.
4. List intermediate checks that no end check backs up. Report only.

Born from: birth-by-use. Lens: End-to-end argument. Parents: vacuous-success-audit, brittle-test-audit.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
