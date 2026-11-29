---
name: drop-path-back
description: Use this whenever a DROP verdict in brain/ideas/2026-11-02_idea-decisions.md needs tracing back through its nearest heading to the line where the idea was first written, so the verdict can be followed to its source.
---

# drop-path-back

1. Run `grep -n 'DROP' brain/ideas/2026-11-02_idea-decisions.md | head -n 5 | cut -c1-160` to list the first five DROP rows with line numbers.
2. For each line number, find the nearest heading above it with `grep -n '^#' brain/ideas/2026-11-02_idea-decisions.md`.
3. Trace the reason text of each DROP row back to the wording of its idea in that heading's section, and quote the matching words.
4. Report the path from verdict to heading to line, and change nothing.

Born from: free-play. Lens: Shannon's inversion. Parents: idea-verdict-hole, decisions-symbiote-pass.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
