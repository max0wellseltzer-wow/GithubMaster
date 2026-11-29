---
name: gated-divergence
description: Compute the cross-venue price divergence of matched markets ONLY for pairs whose match status is CONFIRMED - candidate, review and rejected pairs are listed as GATED-OUT and never priced - with as-of time alignment that drops quotes older than a skew limit, the divergence net of a per-side fee, its z-score against the pair's own history, and flags for STALE legs, missing data and a market used as a leg of two confirmed pairs. Paper-only, it measures and never trades. Use this whenever Max asks whether Kalshi and Polymarket (or any two venues) price the same event differently, whether a cross-venue gap is real after fees, or before quoting a mispricing from a pair list that still holds unconfirmed matches. Pairs with candidate-then-gate, calibration-check and market-impact.
---

# gated-divergence

Catalogue name: `gated-divergence` (#13, "candidate-then-gate x calibration-check").

## The problem

The judged catalogue of 2026-10-16 (CATALOG_JUDGED.md row 13) found no cross-venue divergence calculation anywhere in the library, even though "the open prediction-market edge is structural". It also found that the only safe input is the nerve_center CONFIRMED pairs. candidate-then-gate already proposes and confirms pairs. The missing half is the arithmetic that uses only those confirmed pairs. A gap on a look-alike pair (same words, different settlement rule) looks exactly like a mispricing, and that is the trap this skill closes.

## Procedure

1. Export the pair list from candidate-then-gate as `pairs.csv` with `pair_id,venue_a,market_a,venue_b,market_b,status`. Only `CONFIRMED` (case-insensitive) is priced.
2. Export quotes as `quotes.csv` with `venue,market,ts,price`. `ts` is epoch seconds or ISO 8601. Price both venues on the same scale, for example probability 0..1.
3. Run the tool with your real per-side cost (`--fee`) and the oldest quote you accept (`--max-skew`, in seconds).
4. Read the labels:
   - **OPEN**: the gap beats the round-trip fee.
   - **INSIDE-FEES**: a gap exists but is too small to clear the fee.
   - **STALE**: the latest moment has no fresh quote on both legs.
   - **NO-DATA**: a leg has no quotes.
   - **DUPLICATE-LEG**: one market sits in two confirmed pairs, so one of those matches is probably wrong.
5. A large |z| on an OPEN pair is the alert. Re-check its settlement wording before believing it (calibration-check).

## Tool

```
python gated_divergence.py pairs.csv quotes.csv --fee 0.01 --max-skew 300
python gated_divergence.py pairs.csv quotes.csv --json
python gated_divergence.py --selftest
```
Output (demo files): `P1 OPEN div +0.1000 net +0.0800 z 190.441 n 12 (buy B / sell A)`, `P2 GATED-OUT (status CANDIDATE - not computed)`, `P3 INSIDE-FEES div +0.0050 net -0.0150 z None n 1`, `P4 STALE`.

Selftest: 7 checks (OPEN on a jump, a large z, candidate gated out even with a 0.8 gap, INSIDE-FEES, STALE at 4000 s skew, ISO time, CSV round trip). **Planted 2, caught 2.** Removing the status gate went red; it crashed on the un-indexed leg, which is still a red run. Dropping the round-trip fee (`net = abs(d)`) was caught by the INSIDE-FEES check.

## Limits

The as-of join uses the latest quote at or before each timestamp. It does not interpolate. Fees are flat per side, so spread and depth are not modelled; for those see market-impact. The z-score needs at least 4 aligned points.

Pairs with candidate-then-gate (makes the CONFIRMED list), calibration-check, market-impact and paper-only.

## Provenance

`skill-foundry dry run 2026-10-16: gated-divergence: PASSES ALL GATES (dry run - nothing created)`. Finder top hit: market-impact, norm 0.29 against a 0.6 threshold.
