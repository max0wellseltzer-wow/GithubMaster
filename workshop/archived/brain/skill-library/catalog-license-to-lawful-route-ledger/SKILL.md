---
name: catalog-license-to-lawful-route-ledger
description: Starts from the lawful-route claim in tv-lens/progress.txt and works back to what brain/library/catalog.jsonl promoted, counting source and license values. Use this whenever catalog size is cited as coverage.
---

# catalog-license-to-lawful-route-ledger

1. Run `grep -o '"source": "[^"]*"' brain/library/catalog.jsonl | sort | uniq -c | sort -rn | head -n 5` to see how many of the 81669 rows share one source.
2. Run `grep -o '"license": "[^"]*"' brain/library/catalog.jsonl | sort | uniq -c | sort -rn | head -n 8` to see what the promotion left unstated.
3. Run `grep -n -i -E 'lawful|not yet|unpaid' tv-lens/progress.txt | cut -c1-140` and match each hit to a count above. Report only.

Born from: promotion-tax. Lens: Shannon's inversion. Parents: catalog-admission-gaps, fetch-cap-promotion-cost.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
