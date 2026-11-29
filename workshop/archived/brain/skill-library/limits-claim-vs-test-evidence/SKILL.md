---
name: limits-claim-vs-test-evidence
description: Lists the absolute claims in LEARNING_LIMITS and counts matching evidence in the screener tests. Use this whenever a limit says never, always or cannot and tests.json may hold proof.
---

# limits-claim-vs-test-evidence

1. List claim words with `grep -n -i -o 'never\|always\|cannot\|will not' skill-library/skill-maestro/references/LEARNING_LIMITS_2026-10-22.md | head -20`.
2. Print test lines on the removal claim with `grep -n -i -m3 'remov' tv-screener/tests.json | cut -c1-120`.
3. State what the note takes as given, what the tests confirm or refute, and what evidence is given back. Report only.

Born from: counterweight. Lens: Honorable Harvest (Kimmerer). Parents: zealot-eye, plant-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
