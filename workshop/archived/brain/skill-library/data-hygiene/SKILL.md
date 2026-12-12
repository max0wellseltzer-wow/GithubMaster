---
name: data-hygiene
description: Checklist for trusting a new price or volume data source before any analysis uses it. Use when adding or changing a data source, downloading bars, writing a loader or importer, or when a result looks too good. Every item is a real defect found in this project's data.
---

# data-hygiene

A data file earns trust, it is not given it. For every new source, check these and record the answers:

1. **Granularity.** The response says what bar size it holds, and the loader refuses anything else (Yahoo
   `range=max` returned quarterly AAPL bars labelled as daily).
2. **Duplicate or missing days.** Two bars for one date: refuse. Gaps: count them and say so.
3. **The forming bar.** Never store today's bar as closed.
4. **Breaks.** An open-to-open move of 5x or 1/5 in one bar is a data break, not a price (ABVC rose 4,166x
   overnight, a doubled split factor; CHRD went $0.12 to $27 when it relisted after bankruptcy). Neither a trade
   return nor a baseline may span one. One such bar turned a +0.2% baseline into +1.6%.
5. **Adjustments.** Say which adjustments the prices carry (split-adjusted, dividend-adjusted, neither).
6. **Survivorship.** Delisted names are missing from a "current listings" universe; say so beside any result.
7. **Names that are devices** on Windows (PRN, CON, ...): store as `PRN_.csv`.
8. **Revision.** TradingView revises its recent bars; an exchange does not. Compare against TradingView only on bars
   older than its revision window (about 52 hours).
9. **Provenance.** Where it came from, when, and the sha256 of what was stored (the manifest).
10. **Terms.** Read the source's terms before bulk use. No scripted Kraken access (D74); Max is in the US, so
    Binance.US, not Binance.com or Bybit. A scripted pull of anything is a risk to say out loud.
11. **Staleness.** A file whose last bar is old is dead, not quiet: leave it out of any live screen.

Tools that already enforce some of this: `harvest/us_stocks.py` (1, 2, 3, 7, 9), `experiments/stock_scan.py` (4, 11).

## The tool (ships with this skill)
```python
from bar_hygiene import check_bars, safe_stem, sha256_file
rep = check_bars(bars, declared_days=1, as_of="2026-10-15", crypto=False)
rep["refuse"], rep["warn"], rep["ask"]
```
`python bar_hygiene.py path/to/AAPL.csv --as-of 2026-10-15` / `python bar_hygiene.py --selftest`

Checks items 1, 2, 3, 4, 7, 9 and 11 from the data itself: granularity vs declared bar size, duplicate/out-of-order
dates (refuse) and missing weekdays (counted), the forming bar, 5x / 1/5 open-to-open breaks, non-positive or
inconsistent OHLC, device-name stems, sha256, staleness. Items 5, 6, 8 and 10 come back as `ask` so the report
never pretends a human item was checked. The repo tools above remain the in-repo enforcement.

## Item 8 measured: how far back does this feed revise? (added 2026-10-16)
Item 8 states TradingView's ~52 h window as a fact; for any other feed it has to be measured, and two sessions wrote
the same throwaway for it (e4e41a0f tools/which_feed_revises.py; a77daacc n1/revisions.py, which re-fetched through a
library - no scripted Kraken pulls since D74(c)). tv-harvest's E2 (A->B->A revisions lost) is the cost of not
knowing. Take two snapshots of one symbol some hours apart (or a stored file and a fresh fetch you made by hand),
save both as CSV, then:
```
python revision_window.py --pair tradingview snapA.csv snapB.csv [--pair <feed> a.csv b.csv ...]
tradingview: overlap 190 bars, changed 52, removed 0, new in B 10
  deepest change at 2026-10-07 04:00Z = 51.0 h before A's last bar -> trust only bars older than 51 h (+ a margin) ...
  changed 2026-10-07 04:00Z: close, high
python revision_window.py --selftest      # 11 PASS lines
```
snapA is the earlier fetch. Times may be ISO text or epoch seconds / milliseconds; CRLF files are fine; float noise
under --rel-tol (1e-9 relative) is not a revision; a bar present in A and gone from B is reported as removed. Exit 0
no revisions, 1 revised, 2 bad input. Network-free. Write the measured depth (with its date) beside the feed in the
source's notes, and score / compare only on bars older than it. One pair measures one moment: repeat on a quiet and
a busy day before calling the window known.
No real two-snapshot pair was on disk on 2026-10-16, so the only run so far is the synthetic selftest.
Planted 5, caught 5 (epoch-ms parsing, float tolerance, deepest vs newest change, removed bars, time-column pick).
