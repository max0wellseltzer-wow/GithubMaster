---
name: atlas-tok-cases-holdout
description: Check whether the cases in brain/atlas/tok_cases.json were also used to shape the tokenizer, making the test tell us nothing. Use this whenever the atlas search tests pass.
---

# atlas-tok-cases-holdout

1. Count the quoted strings in the cases file: `grep -o '"[^"]\{3,\}"' brain/atlas/tok_cases.json | sort -u | wc -l`.
2. List those found literally in core.js or app.js: `grep -o '"[^"]\{3,\}"' brain/atlas/tok_cases.json | sort -u | while IFS= read -r s; do grep -rqF --include=core.js --include=app.js -- "$s" brain/atlas && echo "$s"; done`. Check each hit by hand for a special rule.
3. Report hard-wired cases over total as a share, and propose a held-out set to Max without creating it.

Parents: isotonic-calibration (calibrate on one set, judge on another) x hostile-caller-pass (read as someone who wants to cheat) x S3 push to the break and study it

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 2). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
