---
name: mailbox-sha-claim-recheck
description: Check commit shas named in issue 41 comments exist in git and sit on main. Use this whenever Max asks if the mailbox reports are real.
---

# mailbox-sha-claim-recheck

1. Extract 7 to 40 hex tokens from the comment bodies.
2. Run git cat-file -t and git merge-base --is-ancestor for each against main.
3. Print FOUND-ON-MAIN, FOUND-OFF-MAIN and NOT-FOUND counts.

Parents: green-after-red (later comment resolves earlier) x plan-vs-git (items checked against git) x P2 grep before accusing

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
