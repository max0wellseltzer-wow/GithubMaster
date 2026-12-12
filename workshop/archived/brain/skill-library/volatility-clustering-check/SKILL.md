---
name: volatility-clustering-check
description: Checks whether volatility clusters enough to justify volatility based sizing. Use this whenever a strategy sizes by recent volatility.
---

# volatility-clustering-check

1. Fit the GARCH model and read persistence and half-life.
2. Rebuild bars by activity and compare step distributions.
3. If persistence is low, say lagged vol is a weak guide.
4. Print the fitted values.

Parents: garch-vol (persistence and half-life) x event-time (activity-based bars) x VERIFY

Status: Method only: not yet tested on this project.
