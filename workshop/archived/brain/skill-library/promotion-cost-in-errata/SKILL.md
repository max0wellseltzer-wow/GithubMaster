---
name: promotion-cost-in-errata
description: Matches skills-archive names against tv-ledger/errata.md to show which promoted skills left logged costs. Use this whenever a skill is promoted or removed from skills-archive.
---

# promotion-cost-in-errata

1. Run `ls skills-archive | sed 's/\.md$//' | grep -o -F -f - tv-ledger/errata.md | sort | uniq -c` to see which of the 53 names appear in the errata.
2. No output is a valid result. It means no logged cost, not no cost.
3. For each hit, read the errata line and note what was re-pointed or killed. Run `tail -n 3 tv-ledger/errata.md | cut -c1-300` for the newest.
4. For each name, state why it was placed there before suggesting removal. Report only.

Born from: promotion-tax. Lens: Chesterton's fence. Parents: skill-maestro, screen-promotion-vs-errata.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
