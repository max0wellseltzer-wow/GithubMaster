---
name: tests-json-halt-gap
description: Use this whenever tv-screener/tests.json needs a check for what it never records about who stopped a failing test and when.
---

# tests-json-halt-gap

1. Run `sed -n 's/^ *\("[^"]*"\): .*/\1/p' tv-screener/tests.json | sort | uniq -c | sort -rn | head -15` to list its fields.
2. Run `grep -o '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]' tv-screener/tests.json | sort | uniq -c | tail -10` for dates.
3. Look for fields naming a halter, a stop time or a reason. Absent ones are the hole.
4. Draft the missing record in your reply, noting whether stopping is safe for the person. Edit nothing.

Born from: negative-space. Lens: Andon cord. Parents: long-check-economy, branch-followup-scan.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
