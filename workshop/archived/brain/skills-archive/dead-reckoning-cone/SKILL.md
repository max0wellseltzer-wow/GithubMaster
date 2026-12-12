---
name: dead-reckoning-cone
description: Walk a forward record step by step against the cone its own registration predicted - from the registered per-step expected return and volatility compute, at every step, the z-distance of the cumulative return from the registered course and from a zero-edge course, report the first step the path leaves the band (BELOW-COURSE or ABOVE-COURSE), and say how often a path drawn from the registered model itself leaves the same band in the same number of watched steps, so an exit is not over-read. Use this whenever Max asks "is the forward test on track", "is it doing what we registered", watches a forward P&L day by day, wants an early warning that an edge is underdelivering, or is tempted to stop or promote a forward test on one look. Pairs with forward-score, sprt-sequential and hac-forward.
---
# dead-reckoning-cone

## The pitch [IMAGINED]
A navigator with no fix plots position from the declared speed and heading - dead reckoning - and when a star
sight comes in, the gap between the plotted and the real position is the error. A registered forward test also
declares a speed and a heading: an expected edge per step and a volatility. The forward record is the star sight.

## The mechanism [REAL]
After k steps the registered model says the cumulative return should be near k*mu with spread sigma*sqrt(k).
The tool walks the record once and gives z_reg = (cum - k*mu)/(sigma*sqrt(k)) and z_zero = cum/(sigma*sqrt(k)),
the first k where |z_reg| > band, and a seeded Monte Carlo of how often a path from the registered model itself
crosses the band at least once in the same number of steps (it is far above 5%: about 22% for 20 steps at band 2,
over 25% for 200). Why it matters here: forward-score and forward-pipeline judge a forward record by its end
statistic (hit SPRT, Brier); nothing compares the PATH with what the registration promised, so an edge that has
underdelivered for weeks reads only as "not significant yet". Watching every day is a sequential test; the
model-exit probability keeps that honest without a full SPRT.

Closest live skill and the difference: the metaphor gate's nearest was pre-register (coverage 0.28) - it freezes mu
and the bars but never walks a record against them; sprt-sequential tests a hypothesis sequentially but needs a
likelihood model of hits, not a declared drift-and-volatility course.

## Procedure
1. Take mu and sigma from the registration (per step, same units as the record). If the registration has no mu,
   that is the first finding - register one.
2. Run the tool on the forward returns in time order.
3. Read: ON-COURSE (exit 0) / BELOW-COURSE / ABOVE-COURSE (exit 1) with the step it left the cone, and
   INDISTINGUISHABLE-FROM-ZERO when the path is also within the band of a zero-edge course. Compare an exit with
   the model-exit percentage before acting on it; a stop decision belongs to sprt-sequential.

## Tool
```
python dead_reckoning.py returns.txt --mu 0.002 --sigma 0.012 [--band 2] [--field ret] [--sims 2000] [--json]
  dead-reckoning-cone: BELOW-COURSE  (INDISTINGUISHABLE-FROM-ZERO)
    20 steps, cumulative -0.105 vs course 0.04 (mu 0.002, sigma 0.012, band 2.0)
    last z vs course -2.70, vs zero edge -1.96, max |z| vs course 2.70
    left the cone at step 12
    a path from the registered model itself leaves the band within 20 steps 22% of the time - read an exit against that
python dead_reckoning.py --selftest     # 12 PASS lines, SELFTEST OK
```
(Demo returns are invented.) Refuses sigma <= 0, an empty record, non-finite values.

## Proof
Selftest 12/12. Planted 7, caught 7 (sqrt(k) scaling replaced by k, course drift not scaled by k, band made
inclusive, ABOVE never reported, Monte Carlo band scaled by k, zero-like read from the wrong z, sigma = 0 let
through). Two survived the first selftest and earned the one-look 4.6% check and the strong-edge-not-zero case.

## Provenance
skill-foundry dry run 2026-10-16: `dead-reckoning-cone: PASSES ALL GATES (dry run - nothing created)` (top finder
hit pre-register norm 0.32; metaphor gate BUILD, nearest pre-register 0.28, distance-ladder 0.23).

Pairs with forward-score, sprt-sequential, hac-forward, pre-register.
