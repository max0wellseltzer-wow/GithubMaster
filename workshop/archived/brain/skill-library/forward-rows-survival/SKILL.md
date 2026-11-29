---
name: forward-rows-survival
description: Use this whenever you ask which tv-forward notes died unlanded; it counts dated rows, not-landed rows and the field names plans/tests.json repeats.
---

# forward-rows-survival

1. Treat each dated line in tv-forward/progress.txt as an organism. Died means the line says not landed.
2. Run `grep -c '^2026-' tv-forward/progress.txt; grep -ci 'not landed' tv-forward/progress.txt; grep -o '"[a-z_]*":' plans/tests.json | sort | uniq -c | sort -rn | head -n 5`.
3. Survived is dated minus not landed. Recombined is a field name that also appears in the progress lines.
4. Report the three numbers.

Born from: evo. Lens: PaRDeS. Parents: constant-fields-in-signals, forward-line-length-first.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
