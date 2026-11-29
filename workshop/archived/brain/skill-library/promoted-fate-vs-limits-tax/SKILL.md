---
name: promoted-fate-vs-limits-tax
description: Lists the fates in the primordial-soup ledger and sets the summed wave costs against Max's signed limits. Use this whenever a promotion needs its cost checked against a hard cap.
---

# promoted-fate-vs-limits-tax

1. Run `grep -o '"fate": "[^"]*"' brain/ideas/2026-11-01_primordial-soup/ledger.jsonl | sort | uniq -c | sort -rn` to see what was promoted.
2. Run `grep -n 'max_' tv-exec/limits.toml` to read the caps.
3. List promoted names whose cost or checks are unpaid. Keep the safe core unchanged and report only.

Born from: promotion-tax. Lens: Taleb's barbell. Parents: soup-cost-per-name, promoted-phrase-tax-trace.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
