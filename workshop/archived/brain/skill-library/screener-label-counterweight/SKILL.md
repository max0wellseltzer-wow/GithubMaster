---
name: screener-label-counterweight
description: Use this whenever the relevance labels in plans/from_conversations/_index.csv are taken as settled. It checks them against tv-screener/errata.md and asks whether the downside of a wrong label is capped.
---

# screener-label-counterweight

1. Run `awk -F, 'NR>1{print $6}' plans/from_conversations/_index.csv | sort | uniq -c | sort -rn` to see which relevance labels the index assumes.
2. Run `grep -c -i autotrade tv-screener/errata.md plans/from_conversations/_index.csv` to compare how often each file names the label.
3. Following harnesses/stay-honest/counterweight.md, name one silent assumption and print the errata lines that verify or refute it.
4. State whether an uncorrected label costs a bounded or growing amount.

Born from: counterweight. Lens: Convexity. Parents: errata-old-decision-ids, screen-promotion-vs-errata.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
