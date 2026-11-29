---
name: forward-no-profit-wording
description: Scans text fields in the forward chain and its readouts for wording that calls results profitable or tradable. Use this whenever forward results are summarised for Max.
---

# forward-no-profit-wording

1. Run `grep -n -o -i -E "profit|tradable|edge|works" tv-forward/data/forward.chain.jsonl | head -50` to print each hit with its line number.
2. Also grep recent summaries for the same words, and list each hit with the number it relies on.
3. Rewrite each as a plain count or an interval, filed beside the original.
4. Make no change to the chain.

Born from: round-one. Lens: pilot. Parents: alien-anthropologist, chain-query.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
