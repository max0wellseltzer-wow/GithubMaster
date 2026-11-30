---
name: prereg-facts-with-no-expiry
description: Use this whenever the prediction-market pre-registration is reused for a later run. It lists each statement assumed to stay true and asks what observation would end it.
---

# prereg-facts-with-no-expiry

1. Run `grep -n -i -E 'currently|as of|today|honest prior|most replicated|later run' plans/PREREG_prediction_market_calibration_2026-10-12.md | cut -c1-90`.
2. For the fee line (currently 0% maker/taker) and the prior drawn from 3 equity looks, name the window it covers.
3. Write the one observation at harvest that would end each assumption, or "none stated".

Born from: free-play. Parents: pre-register, prereg-skeleton-after-deletion.

Status: Read and kept by a living Claude (useful 2, fascinating 2): lists what a pre-registration assumes stays true and asks what observation would end it; a half-life for prereg facts. Commands checked, status PASS. Not yet shown to help on a real task.
