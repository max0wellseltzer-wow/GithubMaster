---
name: scratch-landed-means-stored
description: Use this whenever a file is called landed because its blob hash was found, to ask whether found means reachable from a branch or only present in a git object store.
---

# scratch-landed-means-stored

1. Run `grep -n "cat-file\|batch-check\|ls-tree\|rev-list" skills-archive/scratch-landing-audit/scratch_landing_audit.py`. The surprise: only cat-file appears, so deleted or unreachable blobs count as landed.
2. Guess A: deleted files leave blobs. Test: a scratch copy of a file deleted from a repo must print landed.
3. Guess B: CRLF forms widen matches. Test: a file with one changed byte must print unlanded.
4. Guess C: the 5 MB skip hides files. Test: compare the skipped count with the scanned count.

Born from: surprise-abduction. Parents: scratch-landing-audit, branch-file-copy.

Status: Read and kept by a living Claude (useful 2, fascinating 2): a blob found by cat-file may be deleted or unreachable, so landed may mean stored; three guesses each with its test. Commands checked, status PASS. Not yet shown to help on a real task.
