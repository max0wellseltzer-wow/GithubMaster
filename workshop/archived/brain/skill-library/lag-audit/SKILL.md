---
name: lag-audit
description: Measure how many bars an indicator, feature or smoother runs behind the news and whether that delay is the price of its smoothing or plain waste - impulse-response centroid lag, step 50% delay, peak delay, overshoot and noise ratio, compared with the EWMA of matched smoothness to give a lag cost in bars, plus cross-correlation lag on real data - after a light-cone causality probe so a look-ahead function is reported as LOOK-AHEAD, never as fast. Use this whenever Max or a session builds or tunes an indicator, moving average, filter or signal, asks how laggy or responsive it is, compares smoothers, or wonders why a signal reacts late. Reverses light-cone; pairs with light-cone, ewma-vol, kalman-filter, ic-decay and fft-spectrum.
---

# lag-audit

Reverses **light-cone**. light-cone forbids a value from using the future. lag-audit flips the angle and asks how much of the past a causal value wastes by reacting later than it has to. Every smoother pays some delay for its noise reduction. The question is whether a given function pays more than the going rate. The going rate here is the EWMA that removes the same share of white noise. Any delay beyond that is waste.

## The tool (ships with this skill)

`lag_audit.py`, pure stdlib, imports `lightcone.probe` from light-cone. Selftest 10/10:

- SMA(10) has lag 4.50 bars, reaches 50% of a step at bar 4, and has lag cost +0.00 against the matched EWMA(0.182): EFFICIENT.
- EWMA(0.2) has lag 4.00, which is (1-a)/a.
- The identity has lag 0.
- An EWMA with an extra 3-bar delay costs +3.00 bars: LAGGY.
- DEMA beats the matched EWMA by 1.47 bars, but only by overshooting 10.7%.
- A centred MA and a 3-bar future shift are both LOOK-AHEAD.
- A running median is flagged nonlinear.
- On a random walk, SMA(10) has a cross-correlation centroid of about 4.5.

```
from lag_audit import measure, report
rep = measure(my_indicator)                 # f(list) -> list of same length; None during warm-up is fine
rep = measure(my_indicator, real=prices)    # adds xcorr_lag {peak, centroid} measured on real data
print(report(rep, "my_indicator"))
```

Fields:

- `lag`: impulse centroid, sum(k*h)/sum(h). This is the low-frequency group delay.
- `lag_step50`: bars until the step response reaches 50% of its final move, linearly interpolated.
- `impulse_peak`: bar of the largest impulse response.
- `noise_ratio`: sum(h^2)/sum(h)^2, the share of white-noise variance that gets through.
- `ref_lag`: lag of the matched EWMA, whose alpha is 2v/(1+v).
- `lag_cost`: `lag - ref_lag`.
- `overshoot`: how far the step response goes past its final value.
- `linear`: whether the function behaves linearly.

Verdicts are LOOK-AHEAD, LAGGY (cost above `tol`, default 0.5 bars), EFFICIENT, or FASTER-THAN-EWMA.

## Uses and limits

- An SMA(N) is exactly as lagged as EWMA(2/(N+1)), so swapping between them buys nothing. A big positive lag cost usually means double smoothing, an extra shift, or a warm-up that holds stale values.
- A negative cost is only possible with overshoot, so the step response will ring. Read `overshoot` before treating a fast filter as better.
- Lag at low frequency is not lag at every frequency. Use fft-spectrum when the band of interest is narrow.
- For nonlinear functions such as medians, clipping or regime switches, the numbers depend on the bump size (`amp`). A median swallows a 1-bar spike, so in that case the impulse is taken from the increments of the step response instead.
- Functions that difference or detrend have an impulse that sums to about 0, so their lag is undefined and the tool refuses.
- Paper-only research.
