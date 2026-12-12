---
name: maker-queue-position-bias
description: Questions how often a simulated passive order sits at the front of the queue by comparing fills with tape volume traded at the price. Use this whenever limit-order fills are assumed.
---

# maker-queue-position-bias

1. Take simulated limit orders at a price level in an hour of Bitstamp or Kraken tape.
2. Sum the traded volume at that exact price after the order time.
3. Compare to a plausible queue ahead; the queue size is unknown, so give the range.
4. State that the fill assumption is the single point of failure.

Parents: bid-ask-trade (record both sides) x fill-quality (cost versus mid) x P3-single-point-of-failure

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
