---
name: tests-json-shape-census
description: Counts the top-level groups inside the single JSON object in tv-tests and pairs the biggest group with a direct analogy. Use this whenever the test file is too large to read and you need its shape first.
---

# tests-json-shape-census

1. Run `python -c "import json;d=json.load(open('tv-tests/tests.json'));print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in d.items()})"`.
2. Surprise to name: 3901 lines open and close as one object, so groups are invisible without this.
3. Take the largest group and say what one entry would feel like if it never failed. Report empty groups.

Born from: birth-by-use. Lens: Synectics. Parents: file-digest-cards, tests-json-registrar.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
