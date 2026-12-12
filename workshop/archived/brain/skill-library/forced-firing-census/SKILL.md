---
name: forced-firing-census
description: Use this whenever you ask which rules in tv-tests/tests.json have a case that makes them fire. Rules with zero or one case come first.
---

# forced-firing-census

1. Run `grep -o -E 'PL[0-9]+|AUDIT-[0-9]+' tv-tests/tests.json | sort | uniq -c` to count cases per rule id.
2. List ids that appear once, and expected ids that are absent, such as AUDIT-0.
3. For each, describe the case you would inject. Do not write it.
4. Report the list before anything else in the file.

Born from: operation. Lens: Hamming. Parents: forced-party-process-trace, tests-json-shape-census.

Status: Method judged by two blind Sonnet judges (useful 3, 2; fascinating 2, 1). Its commands ran, status EMPTY. Not yet shown to help on a real task.
