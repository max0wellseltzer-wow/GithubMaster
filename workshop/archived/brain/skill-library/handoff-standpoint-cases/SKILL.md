---
name: handoff-standpoint-cases
description: Use this whenever the handoff brain/handoffs/2026-11-01_0256_db02b806.md has a one-off claim that needs generalizing to the cases it implies, judged from the position each claim is written from. Reports only.
---

# handoff-standpoint-cases

1. Run `grep -n -i 'efimov\|grok\|slip\|vector\|rate' brain/handoffs/2026-11-01_0256_db02b806.md | cut -c1-140` from the repo root to list lines that state a claim or open item.
2. For each claim, name the position it is written from, such as Claude, Max, or a non-Claude AI, and note whether it still holds from another position.
3. Generalize each one-off claim: write the general form it would need, then list any new case the handoff names that the general form would cover, such as Grok's 31 vectors.
4. Print the general forms and their standpoints in chat only.

Born from: register. Lens: Zhuangzi perspectivism. Parents: handoff-claims-vs-errata, handoff-imports-ledger.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
