---
name: prereg-skeleton-after-deletion
description: Deletes the market vocabulary from a pre-registration labelled EXPLORE and prints which numeric or rejection lines survive. Use this whenever the calibration plan's method is proposed for reuse on another question.
---

# prereg-skeleton-after-deletion

1. Run `awk 'NF{t++;l=tolower($0);if(l !~ /market|favorite|longshot|prediction|calibrat|contract|price/){k++;if(l ~ /[0-9]|reject|kill|two-sided/)print FNR,$0}} END{print k+0,t+0}' plans/PREREG_prediction_market_calibration_2026-10-12.md` to print surviving relations, then surviving and total lines.
2. Run `grep -n 'EXPLORE' plans/PREREG_prediction_market_calibration_2026-10-12.md` to see the label's reach.
3. Report whether a stop condition survives deletion. Following harnesses/create/cagewright.md, do not read any results.

Born from: birth-by-use. Parents: forgery-plan, prereg-everywhere.

Status: Read and kept by a living Claude (useful 2, fascinating 3): deleting the subject vocabulary to see whether a stop rule survives is a new and portable test of a pre-registration. Commands checked, status PASS. Not yet shown to help on a real task.
