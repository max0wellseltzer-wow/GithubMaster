---
name: screener-ask
description: How to answer Max's (or anyone's) questions about screens, saved layouts, "which order", "what are the average conditions", "why are these stocks together", "did this screen work", and live crypto, with the tv-screener command lines - which command, which flags, how to read the verdict, and the traps that already cost time. Use whenever a question is about screening stocks or layouts in C:\Autotrade, whenever you must run python -m screener.layouts / explain / replay / live, and before reporting any ranking to Max.
---

# screener-ask

All commands run from `C:\Autotrade\tv-screener` (PowerShell or Git Bash). The cache is `..\data\stocks\cache`; raw
daily files are `..\data\stocks\yahoo\1d`. Add `--json` to any of them for a program/AI-readable answer
(shapes in `references/json_shapes.md`). Read the exact flags with `python -m screener.<tool> --help`; this page is the
map and the judgement, not a copy of the help.

## Pick the tool by the question
| question | command |
|---|---|
| "Run my saved screens" / "which order do A-E go in by <thing>" | `python -m screener.layouts <layouts.toml> --cache ..\data\stocks\cache --ask "volume gain"` ; Max's saved screens: `--screens ..\screens` |
| "what are the average conditions of the set" | add `--ask conditions` (average VALUES of the hits, per layout / union / universe, plus the centroid layout = the average of the SETTINGS) |
| "can I trust that order" | add `--doubt --csv-dir ..\data\stocks\yahoo\1d` ; quote the verdict line (TRUSTED / FRAGILE + reasons), never just the order |
| "only stocks I would buy" | `--universe liquid-stocks` (close >= 5, dv20 >= $1M, not a fund). `stocks`, `funds`, `liquid`, `all` also exist |
| "why are these stocks together" | `python -m screener.explain --cache ..\data\stocks\cache --target-top 'market."Volume Ratio"' --n 50` or `--layouts f.toml --target-layout A` or `--target AAPL,MSFT` |
| "did this screen work historically" | `python -m screener.replay <layouts.toml> --cache ...` (needs plot rules only, not one-bar facts) |
| "will the order hold next week" | `python living_prompts/tools/nightly_seal.py run` seals and scores; LP-001 is the sealed example |
| live crypto | `python -m screener.live run --layouts f.toml --db data\live\bars.db --products all --minutes 60`; `verify` compares with Coinbase's candles |

Named questions (`--ask`): volume gain, volume gain median, volume change (median), volume change mean, liquidity, dollar volume,
price gain, price gain 5, price gain 20, volatility, near highs - or a raw metric such as `'max rsi.RSI'`. Every answer prints
its definition: copy it into your report.

## The condition language (layouts TOML, one table per layout)
    [A]
    where  = 'rsi.RSI < 30 within 3 and market."Volume Ratio" > 1.5'     # plot rules; > < crosses_above crosses_below fired changed
    latest = "close >= 5 and dv20 >= 1000000 and sector = 'Technology'"   # one-bar facts; >= <= = != and 'text'
    screen = 'screens/liquid_movers.where'                                 # a saved screen; where/latest/screen AND together
`and`, `or`, `not`, parentheses, `atleast 2 of (a, b, c)`. `>=` is refused in `where` (strict rules only); use `latest`.
A stock a condition cannot decide (no value, stale, no data) is UNDECIDED, never false; `not` keeps it undecided.

## Reading an answer (judgement, in order)
1. The verdict word. FRAGILE means at least one of: TAILS (the order by mean differs from the order by median: a few extreme hits
   rule the mean), REACH (a step of the order holds in under 95% of resamples), SEAM (hits end on several dates), COVERAGE (a layout's
   value rests on under 95% of its hits), CIRCULAR (a layout filters on the very plot it is ranked by), ORACLE (a raw-file recheck
   disagreed). Report the reasons, not just "fragile". Only steps that hold >= 95% are findings; the rest are ties.
2. UNDERPOWERED means the test could not have said yes with that many random sets: raise `--perms`, do not read it as "no".
3. Rankings are SELECTIONS ("describes today's hits, not evidence of an edge"). Say how many layouts were compared.
4. Means of ratios and of percent changes are ruled by tiny bases: prefer the median (volume change defaults to it).
5. Liquid stocks first: sub-$5, thin names and funds dominate raw hit lists (alphabetical lists are useless to a trader).

## Traps that already cost time (each from a real failure on 2026-10-11)
- Run tools as `python -m screener.layouts`, never `python screener\layouts.py`; and a module with a `__main__` guard that other
  modules import must hand `__main__` to the imported copy (two copies = two `Ref` classes that never compare equal).
- Never edit `living_prompts/tools/seal_score.py`: LP-001's seal pins its sha256 and the scorer refuses a changed file.
- A speed-up is only used after it is proven equal to the slow path on the REAL cache (`--source tails` is the slow path).
- Write multi-line Python to a file; shell heredocs mangle backslashes and quotes. Backticks in a commit message run as commands.
- The cold read of one indicator database costs 5-20 s on this PC; the latest table (`--source auto`) avoids it for one-bar rules.
- Terms: Kraken is never contacted (D74); Binance.US is allowed-with-conditions and waits for Max.

## Before you report to Max
Numbers pass (every number from a file or run), the verdict word, the universe, the date of the data, what was NOT checked, one screen.

## Speed and the derived files (2026-10-11)
Answers come from `<ind>.cols` and `latest.facts` (copies, vouched by a signature of the source) and fall back to the exact
slow path by themselves; `--source tails` forces the slow path (use it to prove a fast answer). `python -m screener.colstore
build|verify --cache DIR` refreshes / audits the copies. A cross or changed rule that looks back more than 12 bars is read
from the tails by design. Plot names for refusals come from `screener/fast/catalog.py` (a test keeps it equal to the registry).
Live screens print a doubt verdict (COVERAGE, CLOCK, DEPTH, SEAM); a FRAGILE live alert names why.

## The tool (ships with this skill)
```
python ~/.claude/skills/screener-ask/rank_doubt.py groups.json --by median --resamples 1000   # {"A": [v, null, ...], "B": [...]}
python ~/.claude/skills/screener-ask/rank_doubt.py --selftest
# library: from rank_doubt import doubt
```
A portable, repo-free version of the TAILS / REACH / COVERAGE part of the `--doubt` verdict for any "which order do
these sets go in" ranking: median order vs mean order, the share of seeded bootstrap resamples in which each step holds
(< 95% = a tie), groups resting on < 95% decided values, and the "K groups compared" selection line. The repo CLI
(`python -m screener.layouts ... --doubt`) remains the in-repo option and adds SEAM, CIRCULAR and ORACLE.
