---
name: reload-pressure-table
description: Use this whenever the nightly log needs a selection audit of reload pressure, drawn as a table of runs per step with exit codes.
---

# reload-pressure-table

1. Run `grep -o '"step": "[^"]*", "exit": [0-9]*' data/nightly/NIGHTLY_LOG.jsonl | sort | uniq -c | sort -rn` to draw runs per step and exit.
2. Run `grep -c '"dry_run": true' data/nightly/NIGHTLY_LOG.jsonl` and compare with the 222 rows.
3. Write what is on the page, then the question it raises, such as whether dry runs select anything.
4. Say whether GOV's unaudited claim stands, narrows or fails. Report only.

Born from: operation. Lens: Leonardo's saper vedere. Parents: nightly-last-mark-per-step, failed-step-day-trace.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
