---
name: inventory-symbol-orphans
description: Finds symbols that appear in the screener inventory but have no data file, and files without an inventory row. Use this whenever coverage is quoted as a count.
---

# inventory-symbol-orphans

1. Read what an inventory row means with `grep -n -i -E "def |class |symbol|row" tv-screener/screener/inventory.py`, which prints the lines defining rows and symbols.
2. List the data files with `find tv-screener/data -type f | sed 's#.*/##' | sort | uniq | wc -l`, then build the inventory symbol set.
3. Print both set differences with counts.
4. Treat a coverage claim as supported only after those differences are stated.

Parents: bloom-filter (membership) x declared-count (counts reproduce) x TRIAGE-all-counts-reported

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
