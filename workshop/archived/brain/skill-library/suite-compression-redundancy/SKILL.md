---
name: suite-compression-redundancy
description: Use this whenever the tv-tests suite needs a measured estimate of how much of its content repeats, using compressed size as a computable upper bound on description length rather than the true complexity.
---

# suite-compression-redundancy

1. Run `python -c "import json,zlib; x=json.dumps(json.load(open('tv-tests/tests.json'))); print(len(x), len(zlib.compress(x.encode())))"` to get the raw and compressed sizes of the suite.
2. Divide compressed by raw size, then compare it with a control made from the same cases with their string values shuffled. A ratio well below the control means shared structure that a shorter description reuses.
3. Say plainly that this is zlib's upper bound on description length, which depends on the compressor, so it measures redundancy and is not the complexity itself.

Born from: fascination. Lens: Bayes. Parents: minimal-genome, telephoto-compression.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 3). Its commands ran, status PASS. Not yet shown to help on a real task.
