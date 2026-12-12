---
name: suite-count-honesty
description: Report suite results with all counts, passed, failed, skipped, errors and not collected. Use this whenever a test summary is quoted as green.
---

# suite-count-honesty

1. Run the narrow suite with `-q` and capture the last line.
2. Run with `--collect-only -q` and compare the collected count.
3. Report passed, failed, skipped and errors.
4. Mention any difference between collected and registered tests.

Parents: conserve-check (counts must add up) x panorama (stitch partial runs into one view) x TRIAGE

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
