---
name: graveyard-death-fit
description: Tags a new test result with one of the four deaths of GRAVEYARD.md or marks it as fitting none, so new results land on the right check. Use this whenever a result is written up.
---

# graveyard-death-fit

1. Run `grep -n -E 'EXPOSURE|SELECTION|ARTIFACT|COST' GRAVEYARD.md` from the repo root. It prints the four death rows with line numbers and their catching checks.
2. For the new result, state which of the four checks was run and which was not, for instance buy-any-day baseline, luck test, data-hygiene, sourced fees at 0.80% per side.
3. If none fits, record it as a candidate fifth class.
4. A new fact is kept better when it attaches to an existing schema, so name the match. Do not call anything tradable.

Born from: mechanism-card. Lens: pilot. Parents: test-expectation-oracle, extractor-holdout-score.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
