---
name: sweep-grid-recall-card
description: Builds a recall card of the Donchian ETH file's selection facts (variants tried, round-trip cost, hold length) so a compacted session can be checked against it. Use this whenever a summary may have dropped how many variants a result was picked from.
---

# sweep-grid-recall-card

1. Run `python -c "import tomllib,math;d=tomllib.load(open('tv-desk/strategies/donchian_eth_1h.toml','rb'));print(math.prod(len(v) for v in d['sweep'].values()),round(2*d['costs']['per_side'],4),d['risk']['max_hold_bars']/24)"`. It prints 9 variants, 0.016 round trip, 2.0 days.
2. Write those three numbers with `holdout_from` and `nulls` as the card's answer key.
3. After a compaction, ask the session for the same five values without opening the file, and score each as kept or lost.
4. A lost variant count is the costly miss, because it hides the selection that the 999 nulls must pay for.

Born from: seed. Parents: card-truth-check, file-digest-cards.

Status: Read and kept by a living Claude (useful 2, fascinating 2): a recall card of a strategy file's selection facts to score what compaction lost; the variant count is the costly miss. Commands checked, status PASS. Not yet shown to help on a real task.
