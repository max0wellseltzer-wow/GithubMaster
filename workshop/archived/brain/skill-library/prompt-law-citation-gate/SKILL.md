---
name: prompt-law-citation-gate
description: Checks that every rule a prompt cites exists in the cited file at the cited place. Use this whenever a prompt says per rule or by decision.
---

# prompt-law-citation-gate

1. List the citations in the prompt, such as D numbers and file names.
2. Grep DECISIONS.md for each, for example `grep -n "^| D198 " DECISIONS.md | cut -c1-200`.
3. Mark FOUND or MISSING and quote the line found.
4. Do not quote from memory.

Parents: citogenesis-check (down to primary evidence) x plan-closure (every pointer resolves) x VERIFY

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
