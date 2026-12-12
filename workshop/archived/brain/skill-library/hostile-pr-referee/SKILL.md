---
name: hostile-pr-referee
description: Hand a pull request to a different AI whose job is to break it, with no author prose. Use this whenever a change is large or touches shared code and Claude wrote it.
---

# hostile-pr-referee

1. Run `git show --name-only --format=%s HEAD` to list the changed files, then write one-line claims for them in CLAIMS.txt.
2. Give the files and claims, without author prose, to a model from another family with the job to kill each claim.
3. Ask for PASS, FAIL or UNDECIDABLE-FROM-FILES on each.
4. Record the verdicts without editing the packet in response.

Parents: adversary-eye (what could break or be tampered with) x inner-critic (attack the weak spot) x REFEREE

Status: Method using protocol-kit's commands; not yet tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
