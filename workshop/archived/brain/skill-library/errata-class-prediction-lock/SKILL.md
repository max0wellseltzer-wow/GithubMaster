---
name: errata-class-prediction-lock
description: Use this whenever tv-ledger/errata.md is about to be counted, to lock a predicted class split first and then measure the residual as fractions of the entries per class.
---

# errata-class-prediction-lock

1. Before running anything, write in the reply the predicted number of bracket classes and the share of the largest class. Do not revise it later.
2. Run `grep -o '\[[A-Z-]*\]' tv-ledger/errata.md | sort | uniq -c | sort -rn` to count entries per class.
3. Compute the residual as measured share minus predicted share for each class, and the share of entries in classes you did not predict.
4. Report the locked prediction, the counts and the residuals unchanged, and call a miss a result.

Born from: operation. Lens: Curie's residual. Parents: errata-date-strip, predict-then-run.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
