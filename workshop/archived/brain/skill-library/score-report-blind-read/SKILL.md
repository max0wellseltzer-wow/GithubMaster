---
name: score-report-blind-read
description: Lists every field in data/bus/score_report_latest.json, has the expected value written first, then reveals actual values and sample sizes. Use this whenever a score report is about to be summarised from habit.
---

# score-report-blind-read

1. Run python -I -c with json to load data/bus/score_report_latest.json and print leaf paths only, with no values.
2. Write in the reply the value expected for each leaf before any is shown.
3. Print the values and list each leaf where the guess was wrong or could not be made.
4. For every rate or label leaf, check whether a count sits in the same object and list those without one.
5. Report only and do not rewrite the file.

Born from: free-play. Lens: OODA. Parents: predict-then-run, extractor-holdout-score.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.
