---
name: precursor-scan
description: Start from the biggest outcomes and look back - take the top or bottom q tail of returns (or any outcome), decluster overlapping events, and for every named boolean signal compare how often it fired in the k bars before an event with how often it fires in any k-bar window, giving lift with a circular-shift permutation p-value, a bootstrap CI and Benjamini-Hochberg across signals, every row labelled HYPOTHESIS-ONLY. Use this whenever Max asks what came before the big moves, crashes, spikes or blow-ups, wants candidate warning signs or precursors, or has outcomes but no signal yet. Reverses event-stacking; pairs with event-stacking, fdr-control, pre-register, forward-score and signal-nulls.
---

# precursor-scan

Reverses **event-stacking**. event-stacking starts from the signal and asks what followed it. precursor-scan flips the angle: it starts from the big outcome and asks what fired before it. That is the natural question after a crash ("what warned us?"), and it is exactly where hindsight does its damage. The tool therefore labels every result HYPOTHESIS-ONLY. To promote a precursor, pre-register it and test it forward from the signal side with event-stacking or forward-score.

## The tool (ships with this skill)

`precursor_scan.py`, pure stdlib, imports `benjamini_hochberg` from fdr-control. Selftest 7/7:

- A planted precursor, which fires 1 to 3 bars before 60% of top-5% moves, is found with lift 2.58 (CI95 2.31 to 2.85) and survives BH.
- 20 pure-noise signals have mean lift of about 1 and none survives BH. The best noise signal, with lift 1.38 and p = 0.0125, is correctly dropped.
- One firing before a 3-bar burst counts once after declustering, where raw counting would give 3.
- A crash precursor shows lift on the bottom tail and not on the top.

```
from precursor_scan import scan, report
rep = scan(returns, {"vol_spike": vs, "gap_up": gu}, q=0.05, side="top"|"bottom"|"both", k=5)
print(report(rep))
```

- **Event**: an outcome in the chosen tail. Events within k bars after a kept event are dropped, so each look-back window is distinct.
- **Window**: [e-k, e-1]. Bar e itself is excluded, so a signal that fires on the same bar as the outcome gets no credit.
- **Base**: the share of all k-bar windows in which the signal fired. lift = p_event / base.
- **Null**: the signal is circularly shifted by a random offset, which keeps its rate and clustering. The CI is a bootstrap over events. BH is applied across signals at `fdr_q` (default 0.10).

## Uses and limits

- Use it as a candidate generator. Run it after a big move or regime break, take the survivors to `pre-register`, then let event-stacking or forward-score judge them from the signal side on data the scan never saw.
- Lift is not a trading edge. A precursor with lift 3 can still fire in 30% of ordinary windows, and that base rate is printed on every row.
- The window k and the tail q are choices. Scanning several of each is another search, so count those tries (deflated-sharpe, lineage-ledger).
- Outcomes that overlap in time, such as multi-bar returns, cluster on their own. Declustering handles the double counting, but scan one-bar outcomes when you can.
- Paper-only research.
