---
name: diff-claim-extract
description: Turn a diff into the list of claims it implicitly makes about behavior. Use this whenever a diff is large and the commit message is short.
---

# diff-claim-extract

1. Run `git diff --stat` then `git diff` for one file at a time.
2. For each changed function, write what must be true afterward.
3. Put the statements in CLAIMS.json with a decider each.
4. Run `pk.py order CLAIMS.json` and test in that order.

Parents: microscope (expand a dense item into sub-claims) x maintainer-eye (read from a future maintainer's seat) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.
