---
name: handoff-imports-ledger
description: Use this whenever brain/handoffs/2026-11-01_0256_db02b806.md hands over numbers or commitments and you need to know which a sentence demands. Unjustified ones are labelled IMPORT, then checked against each other.
---

# handoff-imports-ledger

1. Run `grep -n -E '[0-9]' brain/handoffs/2026-11-01_0256_db02b806.md | cut -c1-120` to list every line carrying a number.
2. For each number, name the sentence that demands it. If none, label it IMPORT. The closing items (Efimov constant, 31 vectors, a dimension slip) are candidates.
3. Pair commitments that cannot both hold and quote both lines.
4. Report demanded and IMPORT counts. Change nothing.

Born from: register. Lens: Socratic elenchus. Parents: peer-handoff, numbers-pass.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
