---
name: graveyard-tries-vs-rows
description: Compares the number of backtests logged in search_log.jsonl with the six rows buried in GRAVEYARD.md, to show how many tries never became a grave. Use this whenever Max worries about selective memory in results.
---

# graveyard-tries-vs-rows

1. Locate the log with `find . -name search_log.jsonl`. If it prints nothing, say so and stop.
2. Count its lines with `find . -name search_log.jsonl -exec wc -l {} +`. Count the rows of the table "The dead" with `awk '/The dead/{f=1} f&&/^\|/{n++} END{print n-2}' GRAVEYARD.md`, which drops the header and divider rows.
3. Tries with no grave row are the ones remembered selectively.
4. Report the numbers. Nothing here is tradable.

Born from: max-wish. Lens: pilot. Parents: finder-tries-counter, cold-replication.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
