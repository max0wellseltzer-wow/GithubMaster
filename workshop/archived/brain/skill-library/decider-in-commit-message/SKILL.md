---
name: decider-in-commit-message
description: Put the claim, its decider and the decider's result in the commit message. Use this whenever a commit changes behavior.
---

# decider-in-commit-message

1. Write the first line as the claim.
2. Write `Check:` followed by the exact command run.
3. Write `Result:` with the printed line, or UNRUN if not run.
4. Verify with `git log -1 --format=%B` that the three lines are present.

Parents: land-a-change (ritual before landing) x leitner-recheck (claim paired with command) x HONESTY

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
