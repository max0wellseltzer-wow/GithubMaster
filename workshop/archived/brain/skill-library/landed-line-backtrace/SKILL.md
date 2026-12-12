---
name: landed-line-backtrace
description: Starts from each landed line in STATE_PACKET.md and walks back to the plan and errata that produced it. Use this whenever a state claim must be traced to its origin.
---

# landed-line-backtrace

1. Count entries per area with `grep -o '\[tv-[a-z]*\] 2026-[0-9-]*' STATE_PACKET.md | sort | uniq -c | sort -rn | head -n 10`.
2. For one line, name the merge plan and E range it cites, then ask what must have been true one step earlier.
3. Report lines whose cited E range has no entry in that area's errata.md. Change nothing.

Born from: register. Lens: Shannon's inversion. Parents: plan-vs-git, decision-renumber.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
