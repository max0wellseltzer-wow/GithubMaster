---
name: decisions-symbiote-pass
description: Use this whenever reading brain/ideas/2026-11-02_idea-decisions.md for what dropped ideas still offer. It treats DROP rows as hosts for fragments that live beneath kept rows, with scores and written reasons kept in separate columns.
---

# decisions-symbiote-pass

1. Count table rows and drops with `awk '/^\| [0-9]+ \|/{n++} /DROP/{d++} END{print n, d}' brain/ideas/2026-11-02_idea-decisions.md`.
2. Read the numeric scores alone and list the DROP rows scoring 0.25 or higher.
3. Read the reason text alone for those rows, and do not merge it into the score.
4. Name any fragment from a dropped row that a kept row already uses, as a symbiote candidate.
5. Report the candidates only and leave the file unchanged.

Born from: register. Lens: Two-Eyed Seeing (Mi'kmaw). Parents: idea-verdict-hole, idea-kill-log.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
