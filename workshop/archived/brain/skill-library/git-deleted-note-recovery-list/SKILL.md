---
name: git-deleted-note-recovery-list
description: List brain files deleted in git history that were never archived. Use this whenever Max asks whether a note was lost.
---

# git-deleted-note-recovery-list

1. Run git log --diff-filter=D --name-only --format=%h -- brain.
2. For each path test brain/_archive for a file of the same basename.
3. Print deleted-and-archived and deleted-with-no-archive, and give the recovery command git show sha^:path.

Parents: archive-without-bloat (history kept in git) x atavism-check (deleted then returned) x HONESTY never delete unarchived

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
