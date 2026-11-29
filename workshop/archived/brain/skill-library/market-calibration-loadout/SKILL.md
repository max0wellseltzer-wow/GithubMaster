---
name: market-calibration-loadout
description: Lists what the calibration experiment loads, splits it into fetch and score needs, and names the smallest set that covers scoring. Use this whenever an experiment must run with no network.
---

# market-calibration-loadout

1. Run `grep -n -E '^(import|from) |https://|\.json"|subprocess\.run' experiments/prediction_market_calibration.py`.
2. List the loads. numpy, curl through subprocess, two API addresses, markets.json and prices.json.
3. Check that at most three go together. The two endpoints duplicate each other's job, and curl conflicts with a no-network run.
4. Name the smallest set for the score mode at lines 302-303, which is numpy plus the two cached files.

Born from: loadout-count. Parents: minimal-genome, mission-minimal-set.

Status: Read and kept by a living Claude (useful 2, fascinating 1): splits what an experiment loads into fetch and score needs and names the smallest set that runs with no network. Commands checked, status PASS. Not yet shown to help on a real task.
