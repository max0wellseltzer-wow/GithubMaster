---
name: brain-context-claim-check
description: Verify the statements in brain/CONTEXT.md now and next against files and git. Use this whenever a session begins from CONTEXT.md.
---

# brain-context-claim-check

1. Extract paths, shas and counts from brain/CONTEXT.md.
2. Test each with ls, git cat-file or wc.
3. Print VERIFIED, FAILED or UNVERIFIABLE-AS-STATED counts and the failed lines.

Parents: card-truth-check (card against today) x view-from-zero (what exists) x S4 cheap decider first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
