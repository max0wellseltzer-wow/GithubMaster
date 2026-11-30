---
name: filter-sensitivity
description: Rerun one verdict (mean excess return per trade and its p-value, clustered by date if asked) across a small grid of universe floors - price, dollar volume, listing age or any numeric column - and label it FILTER-FRAGILE when significance or the sign flips between cells, ROBUST-SIGNIFICANT when every cell agrees, ROBUST-NULL when none is significant. Makes "how much does this depend on the universe filter?" a reported number instead of a hidden fork. Use this whenever Max or a scan reports an edge, excess return or p-value on a stock universe, when a result came from unfiltered or penny/illiquid names, before promoting a screen, and when asked "does it survive a price floor?", "is it just cheap stocks?", "is this robust to the universe?". Paper-only research. Pairs with fork-audit, regime-split, signal-nulls, finders-discipline habits and deflated-sharpe.
---
# filter-sensitivity

## The problem (deep mine B, read 2026-10-16)
Max's RSI-cross-30 + Volume Spike condition was scanned twice (`scan_w4.txt` vs `filtered.txt` in scratch e4e41a0f):
- unfiltered, 2,485 stocks: excess **+0.077%** per trade, p = 0.08
- close >= 5 and dollar volume >= 1M, 3,144 stocks: excess **-0.031%**, clustered p = 0.585
The near-edge lived in cheap, illiquid names. Nobody made the verdict's dependence on the universe filter a
reported number, so the first line could have been quoted alone.

## Procedure
1. Export one row per trade/event: the excess return, every column a floor might apply to, and the entry date
   (trades on the same day share shocks: always pass `--cluster date`).
2. Declare the grid BEFORE looking: 2-3 values per floor, the loosest first (0 = no floor). Keep it small;
   a 5x5x5 grid is a search, not a robustness check.
3. Run the tool. Read the verdict line, then the table.
4. FILTER-FRAGILE -> report the verdict per cell, never the best cell alone; the edge (if any) is a property of
   the filtered-out names (costs and fills there are worst). ROBUST-SIGNIFICANT -> still goes through
   fdr-control / deflated-sharpe for the number of conditions tried. ROBUST-NULL -> a consistent no-edge.

## The tool (output shape, filled with the incident's two published cells; "..." = not recorded)
```
python filter_sensitivity.py trades.csv --ret excess --cluster date --floor close=0,5 --floor dollar_volume=0,1e6
         close   dollar_volume       n clusters        mean       t       p  status
             0               0    2485 ...      +0.00077 ...   0.080  ns
             5         1000000    ...           -0.00031 ...   0.585  ns
VERDICT: FILTER-FRAGILE - sign flips ... (alpha 0.05, min n 30)
python filter_sensitivity.py --selftest
```
Exit 3 on FILTER-FRAGILE, 0 otherwise. Cells under `--min-n` rows are INSUFFICIENT and not judged.
Clustered SE: sum residuals per cluster, G/(G-1) correction, t with G-1 df. Student-t p via the regularised
incomplete beta (stdlib).

## Proof (selftest 12/12)
t p-values match the textbook (t(4)=2.776 -> 0.05); planted worlds: edge only in cheap/illiquid names ->
FILTER-FRAGILE, edge everywhere -> ROBUST-SIGNIFICANT, no edge -> ROBUST-NULL; same-day shocks shrink the
clustered |t| far below the naive one; thin cells marked INSUFFICIENT; judge rules checked on hand-made cells.
Planted 5, caught 5 (sign rule and->or, off-by-one significance rule, clustered SE too small, any() for all()
in the floor filter, p halved).

## Limits
A floor is a cut on a column you already have; delisted names missing from the file stay missing (survivorship).
Pairs with fork-audit (an added filter is a fork), regime-split (conditioning on time instead of universe),
signal-nulls, fdr-control and deflated-sharpe.

## Provenance
- skill-foundry dry run 2026-10-16: `filter-sensitivity: PASSES ALL GATES` (finder top hit signal-nulls norm 0.15 vs 0.6; metaphor BUILD; no collision).
- Concrete use: rerun Max's RSI-cross-30 + Volume Spike scan export (the per-trade rows behind scan_w4.txt / filtered.txt) with --floor close=0,5 --floor dollar_volume=0,1e6 --cluster date so the flip prints as one verdict line instead of two files read side by side.
