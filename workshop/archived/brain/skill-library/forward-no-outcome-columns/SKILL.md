---
name: forward-no-outcome-columns
description: Lists what a SIGNAL row of tv-forward/data/forward.chain.jsonl records and what it lacks for a later check (price, result, time ahead), and measures the blank bars_ago field. Use this whenever you want a hit rate from this chain.
---

# forward-no-outcome-columns

1. Run `tail -n 1 tv-forward/data/forward.chain.jsonl | grep -o '"[a-z_]*":'` to list the keys of body.row, then mark which hold a price, close time, result or later bar.
2. Run `grep -iE '"fired":"?true' tv-forward/data/forward.chain.jsonl | grep -c '"bars_ago":""'` to count fired rows with bars_ago empty; compare with the 15,458 total.
3. State that no key records a later outcome, so the chain alone gives no hit rate, and find bar data with `grep -rl data_hash --include=*.py .`.
4. Nothing here is a trade call.

Born from: negative-space. Lens: pilot. Parents: bid-ask-trade, replay-recorder.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 2, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
