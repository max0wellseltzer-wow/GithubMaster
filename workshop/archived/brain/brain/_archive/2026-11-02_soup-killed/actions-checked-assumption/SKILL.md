---
name: actions-checked-assumption
description: Use this whenever you doubt what a checked row in ACTIONS.jsonl means, since silence from a checked symbol may be read as no dividend.
---

# actions-checked-assumption

1. Run `cut -d'"' -f12 data/stocks/ACTIONS.jsonl | sort | uniq -c` to count rows per kind.
2. State the assumption three ways: checked means none exist, means unknown, means the fetch succeeded.
3. List tv-shapes and look in tv-shapes/tests.json for any test separating these readings. Print what you find and claim nothing beyond it.

Born from: counterweight. Lens: Shannon's restatement. Parents: checked-only-symbol-accounting, dividend-outlier-sweep.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
