---
name: tests-json-overflow-triage
description: Finds the widest lines in tv-tests/tests.json, names the container each overflows and proposes a repair. Use this whenever the test file grows and you must decide what to split, quarantine or supersede.
---

# tests-json-overflow-triage

1. Run `awk '{print length($0), NR}' tv-tests/tests.json | sort -rn | head -5`.
2. Open each line number with sed -n and name the key that holds it.
3. For each, propose one of split, quarantine with an expiry date, or supersede, and say which content you would keep.
4. Report proposals only. Do not edit the file.

Born from: register. Lens: Shevirah and tikkun. Parents: vessel-overflow-count, five-bin-test-triage.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
