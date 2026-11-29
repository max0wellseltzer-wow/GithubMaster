---
name: preflight-claim-proof
description: Tests a go-live preflight by making it fail on a planted problem. Use this whenever a checklist reports that tv-exec is ready.
---

# preflight-claim-proof

1. Run the live-preflight skill read only and record every green line. Review earlier rulings with `grep -n -i "preflight" DECISIONS.md | cut -c1-200 | tail -n 10`.
2. In a temp copy plant one fault per line, such as a missing key or lifted lock.
3. Confirm each fault turns its line red.
4. Report lines that stayed green as unproven gates.

Parents: live-preflight (read only go-live list) x self-attacking-referee (measure the judge on fake data) x VERIFY, fail-first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 2). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
