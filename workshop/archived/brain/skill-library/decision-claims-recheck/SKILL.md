---
name: decision-claims-recheck
description: Splits the 2026-10-27 line of brain/_decisions.md into its claims and checks which still hold in git. Use this whenever a short decision line is quoted as current.
---

# decision-claims-recheck

1. Read the line with `grep -n '2026-10-27' brain/_decisions.md`. It claims the brain is a third memory, lives at C:\Autotrade\brain, is committed for a GitHub backup, and that Autotrade is not moved into it.
2. Test the committed claim with `git ls-files brain | wc -l` and `git log -1 --format=%cs -- brain`.
3. Mark each claim holds, partly, or unknown. The skill adds no lines to the file.

Born from: lens-verbalized. Lens: pilot. Parents: brain-context-claim-check, plan-vs-git.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
