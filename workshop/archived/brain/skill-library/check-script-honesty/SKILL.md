---
name: check-script-honesty
description: Reads what a project's check script really runs before saying it passed. Use this whenever a result cites check.bat or check.sh as proof.
---

# check-script-honesty

1. Read the project's tests.json and check.sh.
2. List which tests the script runs.
3. Compare with the count recorded.
4. Say which tests were not run.

Parents: mise-en-place (list what a script reached for) x declared-count (count must match) x HONESTY

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
