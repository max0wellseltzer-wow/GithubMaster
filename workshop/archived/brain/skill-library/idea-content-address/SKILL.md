---
name: idea-content-address
description: Use this whenever you need a content identity for brain/ideas/2026-10-27_how-ideas-reproduce.md and the idea files it cites, so any later edit shows as a changed identity.
---

# idea-content-address

1. Read the idea file (21 lines) and note each other idea file it names.
2. Run `python -c "import hashlib;print(hashlib.sha256(open('brain/ideas/2026-10-27_how-ideas-reproduce.md','rb').read()).hexdigest())"` from the repo root to get its identity.
3. Run `grep -o '[0-9-]*_[a-z-]*\.md' brain/ideas/2026-10-27_how-ideas-reproduce.md | sort -u` to list the idea files it cites.
4. Hash each cited file the same way and show each identity beside the file that cites it.

Born from: free-play. Lens: Git and Merkle trees. Parents: idea-offspring-citation-check, safe-bulk-edit.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
