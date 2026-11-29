---
name: tag-archive-before-branch-delete
description: List remote branches lacking an archive tag and verify the tag sha for those that have one. Use this whenever Max approves branch deletion.
---

# tag-archive-before-branch-delete

1. Run git tag -l "archive/*" and git branch -r.
2. For each approved branch confirm a tag archive/<branch> exists with git rev-parse matching the branch tip.
3. Print READY or NOT-READY per branch and delete nothing.

Parents: consent-scope (approved list versus actual targets) x archive-without-bloat (keep history) x HONESTY name the decider and run it

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
