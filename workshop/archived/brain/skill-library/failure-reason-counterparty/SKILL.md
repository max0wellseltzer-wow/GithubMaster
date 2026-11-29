---
name: failure-reason-counterparty
description: Counts why bars never arrived and which conversations flagged it, for research only. Use this whenever asking who is forced to act on a data gap.
---

# failure-reason-counterparty

1. Run `cut -f3 data/stocks/FAILURES.txt | sort | uniq -c | sort -rn | head -5` to see which process refused.
2. Run `cut -d, -f6 plans/from_conversations/_index.csv | sort | uniq -c` to see which relevance labels hold the sessions.
3. Read both outputs twice; on the slow pass, write the one phrase that stops you.
4. Say whose record that phrase is: the data source, the symbol list, or the notes. Report only.

Born from: market-fire. Lens: Lectio divina. Parents: counterparty-view, operations-researcher.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
