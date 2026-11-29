---
name: coupled-change-memory
description: Finds memory files that always change together. Use this whenever a change in one brain file requires another.
---

# coupled-change-memory

1. Run `git log --name-only --pretty=format: -- brain | sort | uniq -c | sort -rn | head -n 20` to see which brain files change most often.
2. Count pairs changing in the same commit.
3. List pairs with high confidence.
4. Suggest which could be merged or generated.

Parents: linkage-map (co-change support and confidence) x union-find (groups) x TRIAGE dependency tree

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
