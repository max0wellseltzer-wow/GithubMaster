---
name: handoff-claims-vs-errata
description: Finds claims in the Primordial Soup handoff that tv-screener/errata.md can confirm or contradict, and names what the handoff leaves unsaid. Use this whenever a handoff lists findings that nobody has cross-checked against the errata log.
---

# handoff-claims-vs-errata

1. Read the last line of brain/handoffs/2026-11-01_0256_db02b806.md and pull out the named findings.
2. Run `grep -n -i -E "efimov|31 vectors|dimension|plants" brain/handoffs/2026-11-01_0256_db02b806.md tv-screener/errata.md` to print matching lines from both files.
3. Name the empty hub. A finding with a hit only on the handoff side has no errata evidence.
4. Print the evidence lines and the gaps. Edit neither file.

Born from: counterweight. Lens: Laozi's empty hub (ch. 11). Parents: errata-class-counterparty, cagewright-findings-no-verdicts.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
