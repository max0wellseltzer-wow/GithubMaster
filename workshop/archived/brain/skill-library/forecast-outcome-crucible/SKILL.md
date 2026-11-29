---
name: forecast-outcome-crucible
description: Use this whenever forecasts in the ladder file are read as results; it computes the Brier mean and checks whether y is a recorded outcome or only a default zero.
---

# forecast-outcome-crucible

1. Quote id 6, 'Rewriting Max's words into search words lifts the finder's top-8 by at least 5 of 45', with p 0.5 and y 0, and the NEXT line asking Max to answer FORECAST_B in tv-desk/progress.txt.
2. Run `python -c "import json;r=[json.loads(l) for l in open('brain/ideas/2026-11-01_ladder/forecasts.jsonl')];print(len(r),sum((x['p']-x['y'])**2 for x in r)/len(r))"`.
3. If every y is 0 with no resolving record, the score only mirrors p squared. Discard it as evidence, keep the forecasts. Restrict if outcomes are partial.
4. Grade S0 to S3. A null result is a full success.

Born from: crucible. Lens: Sower (Mark 4). Parents: calibration-check, decorative-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
