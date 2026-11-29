---
name: rot-alarm-latency
description: Estimate how long after a real edge dies a monitor would raise the alarm - simulate the edge's death at many random dates in a real return series (subtract the mean from the death date on, keep the noise), run the monitor (rolling-mean, CUSUM or your own FILE.py:func) and report the median, IQR and p90 latency in days, the miss rate within a horizon, the early-alarm rate while the edge was alive and the alarm share on the real series. Use this whenever Max asks how fast we would notice a screen, strategy or signal stopped working, before trusting a decay or health monitor, when choosing a monitor window, or for a "you would know about N days after death" line beside a forward record. Pairs with self-attacking-referee, forward-score and changepoint.
---
# rot-alarm-latency

## The problem
A monitor that "watches for rot" says nothing about WHEN it would notice. Deep mine C (scratch d7d9593f, 10-12 to
10-13; read 2026-10-16) found `rot_delay.py`: simulated deaths put the alarm a median 65 days after death (25-155),
and `rot_overlap.py` matched 46/200. That number never reached any screen card. self-attacking-referee measures a
judge's false-alarm rate and power; it does not measure delay. This tool gives the delay, with its misses and its
false alarms on a living edge, for any monitor.

## Procedure
1. Take the strategy's per-period returns (daily: `--period-days 1`; weekly: 7).
2. Run the default rolling monitor, then the one you actually use (`--monitor mymon.py:alarm`,
   `alarm(returns) -> list[bool]` one flag per period).
3. Read latency WITH the early-alarm rate: a monitor that fires early on noise has short latency for free.
   A miss rate above 0 means some deaths go unseen for the whole horizon.
4. Put the line beside the screen or strategy: "rot alarm: median N days (IQR a-b), misses m%, early e%".

## Tool
```
python rot_latency.py returns.txt [--column ret] [--monitor rolling --window 60 | cusum --k 0.5 --h 5 | FILE.py:func]
                      [--trials 300] [--warmup 120] [--horizon 250] [--seed 7] [--period-days 1] [--json]
  monitor rolling on 800 periods, edge 0.010018/period, 60 simulated deaths
    latency (days): median 19.0  IQR 19.0-23.5  p90 41.1
    missed within 200 periods: 0%   early alarm while alive: 0%   alarm share on the real series: 0%
python rot_latency.py --selftest      # 15 PASS lines
```
The example is the selftest's strong-edge world (window 20): a mean-below-zero rule cannot fire before the whole
window is past the death, so latency is about one window - the cost of the window is visible.

## Proof
Selftest 15/15. Round 1 planted 10, caught 7: the 3 misses were real gaps (window start off by one, alarms after
the horizon counted as hits, too-short refusal untested) - 3 tests added; round 2 planted 10, caught 10.

## Provenance
skill-foundry dry run 2026-10-16: `rot-alarm-latency: PASSES ALL GATES (dry run - nothing created)` (top finder
hit self-attacking-referee norm 0.21). Source [REAL: deep mine C section 4 item 8, rot_delay.py median 65 days].

Pairs with self-attacking-referee, forward-score, changepoint, erosion, sprt-sequential.
