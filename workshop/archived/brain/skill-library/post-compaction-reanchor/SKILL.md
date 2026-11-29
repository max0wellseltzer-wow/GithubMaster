---
name: post-compaction-reanchor
description: Rebuilds the goal and tag state after a compaction or resume from the saved log instead of memory. Use this whenever a session has just been resumed, compacted or handed over.
---

# post-compaction-reanchor

1. Read the head of the session log for the pinned goal and run `pk.py ledger LOG`.
2. Compare the goal with the last user message. If they disagree, say so before working.
3. Check the model in use and name it.
4. Log a resume tag so the ratio stays continuous.

Parents: handback-rescue (recover from the transcript) x prove-the-read (show what was actually read) x DRIFT

Status: Method using protocol-kit's commands; not yet tested on this project.
