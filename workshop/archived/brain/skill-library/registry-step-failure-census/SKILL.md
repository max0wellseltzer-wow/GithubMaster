---
name: registry-step-failure-census
description: Counts nonzero returncodes per command step across registry check receipts and bins them by kind. Use this whenever Max asks which of ruff, mypy or pytest steps actually fail in the recorded history.
---

# registry-step-failure-census

1. Parse the file with python -I, streaming line by line, reading body.details.steps where present.
2. Group by cmd shape and returncode; report counts for every bin, including zero and rows with no steps.
3. List cmd shapes seen once only and say they are single sightings.
4. Print totals so the bins sum to the row count.

Born from: round-one. Lens: pilot. Parents: failed-step-census, gate-registry.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Not yet run on real work.
