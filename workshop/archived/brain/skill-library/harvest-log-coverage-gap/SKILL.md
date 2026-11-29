---
name: harvest-log-coverage-gap
description: Compares the 1103-line harvest log with its closing total of 80017 items and says which level the gap sits at. Use this whenever brain/library/harvest.log is cited as evidence of what was harvested.
---

# harvest-log-coverage-gap

1. Run Format-Hex -Count 3 on brain/library/harvest.log and report whether the first header carries a byte order mark.
2. Count section headers with Select-String -Pattern "^\[" and the lines under each.
3. Compare any per-section counts to the final line, catalog.jsonl 80017 items. That is about 72 items per log line.
4. Label each gap parameter (a number off), rule (what the log records) or goal (what it is for). Report the highest level that explains it.

Born from: birth-by-use. Lens: Meadows's leverage ladder. Parents: closing-line-value, decision-menu.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.
