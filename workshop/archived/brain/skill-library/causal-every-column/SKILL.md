---
name: causal-every-column
description: Run later-data deletion on every input column, not only the indicator. Use before trusting a causal certificate on adjusted prices or derived fields.
---

# causal-every-column

1. List every column the signal reads, directly or through a helper.
2. For each, truncate later bars and compare past values.
3. Back-adjusted prices commonly fail; compute signals from values known at that date.

Parents: Trap X6 (back-adjusted prices moved 9%) x data-hygiene

Status: Method only: not yet tested on this project.
