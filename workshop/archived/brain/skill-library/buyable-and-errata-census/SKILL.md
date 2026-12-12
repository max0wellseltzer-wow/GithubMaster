---
name: buyable-and-errata-census
description: Gives an honest row count of buyable.json and the errata lineage in tv-lab/progress.txt, then states which relations hold in both. Use this whenever you cite how many names survived or how an errata replaced earlier scores.
---

# buyable-and-errata-census

1. Run `python -c "import json;d=json.load(open('data/stocks/buyable.json'));print(len(d));print(sorted(d)[:3]);print(type(next(iter(d.values()))).__name__)"` for count, sample keys and value type.
2. Run `grep -o 'E[0-9][0-9]*' tv-lab/progress.txt | sort | uniq -c`. E6 reviews E3 to E5, which is the recombined set.
3. Compare relations only, such as replaced by, kept after review, merged. Say died is unknown unless a field records removal.

Born from: evo. Lens: Gentner structure mapping. Parents: buyable-claim-vs-lab-dates, progress-lineage-names.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
