---
name: Inspiration Library
purpose: create
when: Standing sources to draw from when making things
source: C:/Autotrade/protocols/INSPIRATION_LIBRARY_v0_1.md
---
# INSPIRATION PROTOCOL LIBRARY (v0.1)
Draft 2026-10-07, max-70 (head organizer). To LAND at C:\Autotrade\protocols\ when the pen is free.

**Why this exists.** A trading strategy has a dozen-plus components, and no single AI-moment holds
them all — so strategies come out half-formed (a great entry with no exit, a signal with no regime
gate, a backtest with the wrong null). These protocols HOLD the full component set, so the AI designs
completely instead of from whatever it happened to remember.

**Two modes.** STATE-PACKET: load a protocol and fill it by hand (minutes, no compute). NETWORK: run
it through our code — the question-engine generates filled panels, fascination logs them, evolve.py
evolves them, and harness.strategy -> premium test -> autopsy grade them.

**The shared honest core (every protocol inherits it).** The null MATCHES the claim (premium ->
premium test; timing -> matched/rotation null; structural -> placebo clock); fitness is OUT-OF-SAMPLE;
every variant is counted in the Tries Log (deflation); the verdict is a SEALED PREDICATE
(predicate.py), computed not typed; selection uses calibrated_argmax (select.py) against each option's
own null. An inspiration that can't fool itself.

Grounded in our code: 47 .pine indicators; harness.strategy / evaluate / autopsy / select / predicate /
nullmodel / tries; the premium test; the power ledger (MDE); evolve.py; the fascination overlay.

---

## P1 — THE STRATEGY PANEL (completeness)
Every slot must be filled. An empty slot is a forgotten component — the protocol's job is to make
the omission visible.

| # | Component | Our options | Frontier rule | Null / kill |
|---|---|---|---|---|
| S1 | Edge type | timing / risk-premium / structural / mean-reversion / relative-strength | timing is UNTESTED+underpowered here -> prefer premium (trend/carry) or structural (clock) | premium->premium test; timing->matched null; structural->placebo clock |
| S2 | Universe & data depth | 6 assets; 1d(2yr)/1w(13yr) | deep history is the binding constraint; weekly sees more | MDE > effect -> UNDERPOWERED |
| S3 | Signal / entry | any .pine (supertrend, donchian, ema_cross, macd, rsi, ...) | - | look-ahead -> deletion test |
| S4 | Regime gate | adx_dmi / aroon / vortex / volatility / the funding clock | gating out chop is where trend stops bleeding | random gate of equal on-time (F08) |
| S5 | Exit | trend break / chandelier trail / time limit / target / regime-off | - | unseen resolution refused (exits.py) |
| S6 | Direction | long / flat / short | - | short runs the failure museum |
| S7 | Sizing | fixed / vol-target(ATR) / risk-parity | vol-target cut drawdown in both regimes | - |
| S8 | Portfolio / correlation | effective-bets, ruin-overlap books | 6 alts ~= 1.5 bets; the corr de-risk overlay is FALSIFIED (just de-leveraging) -> keep as plain sizing only | - |
| S9 | Costs / fills | fee+slippage tier, funding, next-open fill | use the real Kraken fee (Q6), not an assumed 0.26% | cost-fragility at 2x/5x |
| S10 | Risk gates | max-DD, max-pos, museum shocks, D22 | paper-only, always | - |
| S11 | Null & evaluation | the null that MATCHES S1; power/MDE; tries-deflation; PBO; sealed predicate | the honesty core | verdict computed, never typed |
| S12 | Lifecycle | edge half-life, retest/retract, shadow->promote | edges decay | half-life expiry |

---

## P2 — EVO (evolution: death / sex / mutation)
Genome = a filled P1 panel; genes = slot values. Runs on autotrade-83's evolve.py. Full spec:
scratch EVO_protocol_v0_1.md. In brief:
- DEATH (competition/elimination): tournament on HONEST out-of-sample fitness; the weak die; only a
  holdout survivor reproduces.
- SEX (networking / permanent exchange): crossover of panel gene-blocks, PLUS the collector + the
  three AI sessions as a shared gene pool (a gene any of us proves good recombines into strategies
  none of us designed — permanent, on disk). This is where innovation enters.
- MUTATION: perturb one gene; credited only if it beats blind mutation of the same size (C08).
- THE FORCE THAT KEEPS IT HONEST: continuously evolve on PURE NOISE; the champion must pass the gates
  no more than chance (F13). If noise wins, fix the gate, don't ship the winner. Pre-register the
  budget + holdout split; count every genome in the Tries Log. Evolution won't conjure an edge the
  data can't show (the MDE still binds) — it searches the panel space efficiently and red-teams our
  own gates.

---

## P3 — EDGE-TYPE PANELS (filled templates; one line per slot)
How P1 instantiates for each surviving edge family. Timing is omitted on purpose (untested/underpowered).

**3a. Trend-Premium (RGTC) — buildable now:**
S1 premium | S2 BTC+ETH d+w | S3 supertrend | S4 adx_dmi>=25 | S5 ST-sell / chandelier / ADX<20 |
S6 long/flat | S7 vol-target | S8 plain de-leverage (overlay falsified, sizing only) | S9 real fee |
S10 maxDD + D22 | S11 premium test + sealed predicate + PBO + MDE | S12 half-life. KEEP iff maxDD cut
>=30% AND Calmar up AND premium-CI positive in BOTH regimes; survives 2x-5x cost.

**3b. Structural / Clock (funding or settlement) — NEEDS multi-venue data (Q4/Q31):**
S1 structural | S2 a venue with an odd clock (8h vs 1h funding; a settlement window) | S3 phase-to-
next-event feature | S4 the event window | S5 time-limit exit at/after the event | S6 against the
paying/crowded side | S7 small fixed | S8 n/a (event trades) | S9 per-venue fees | S10 D22 | S11
PLACEBO-CLOCK control (shift the clock; NOT the timing null) + both-halves agreement | S12 re-check
when the venue changes the rule.

**3c. Carry (funding) — NEEDS funding data (funding loader + Q31):**
S1 risk-premium (carry) | S2 two funding instruments/venues | S3 the funding-rate signal | S4 regime =
funding sign/percentile | S5 roll/exit on funding flip | S6 the receive-funding side | S7 basis-risk-
scaled | S8 pair the legs | S9 funding + fees on BOTH legs | S10 D22 + a basis-drawdown cap | S11 vs a
reversed-leg control, net of fees | S12 funding-regime change.

---

## P4 — THE STRATEGY CAGE (inspiring restrictions; cross-pollinated from CAGEWRIGHT v0.1, Max's math-side protocol, S2)
A restriction is inspiring when it makes the OBVIOUS answer illegal and keeps an EXCELLENT one possible.
In trading the obvious answer IS the overfit backtest — so a cage turns P1+EVO from a filter into a
generator: forbid the obvious up front, force invention. (CAGEWRIGHT is Max's; this is a cross-pollinated
trading instance — his protocol files are read-only to us, craft only.)

Five parts per restriction (CAGEWRIGHT's KILL / ANCHOR / LOCK / DOOR / SPARK), for strategy design:
- KILL — name + ban the obvious answer. Trading forms: BURNED ANSWERS (the AI lists its 3 most obvious
  configs — e.g. RSI-14 oversold, MACD cross, golden cross — and all 3 are forbidden); BAN THE
  BEST-OF-SWEEP (no parameter value that won the in-sample sweep — kills horizon-fishing, ERRATA E13,
  which select.calibrated_argmax already fights); BAN THE LONE INDICATOR (must combine >=2 independent families).
- ANCHOR (never negotiable) — the honest checks: the matched null (per edge type), out-of-sample fitness,
  tries-deflation, cost-fragility, D22. Distance from the default WITHOUT truth scores ZERO (CAGEWRIGHT's
  rubric = our null / OOS / PBO).
- LOCK (one route-bending rule) — e.g. premium-framed only (judged vs buy-and-hold, never timing); or
  regime-invariant (must work in BOTH the weekly bull and the daily bear); or no lookback tuned on this data.
- DOOR (a legal excellent answer exists) — the trend premium (century of evidence) and funding carry
  survive the cage, so an honest config is reachable.
- SPARK — the restriction should excite its maker, not merely constrain.

Severity dial 1-5, cap 3 restrictions at once (heavier rulebooks breed ritual, not invention — CAGEWRIGHT's
pilot finding). The key pre-check: ask the plain question first and confirm your cage actually makes the
obvious strategy ILLEGAL; if the obvious answer is still legal, the cage is decorative.

Composition: a cage is a CONSTRAINT on P1's gene space — it makes certain slot-combos illegal, pruning the
obvious/overfit region BEFORE EVO (P2) searches what's left. Cages shape the space; EVO explores it; the
honest core grades it.

Example (RGTC, caged): the plain answer is "RSI-oversold + MACD-cross, params best-of-sweep." Cage: KILL
those two (burned) + ban best-of-sweep params; ANCHOR the premium test + OOS; LOCK regime-invariance; DOOR
the trend premium. That forces a non-obvious, robust, premium config — which is exactly RGTC's
supertrend + ADX + chandelier, judged in both regimes.

---

## HOW TO USE
- DESIGN one strategy: load P1, fill all 12 slots (P3 gives a starting template for the edge family).
- EXPLORE many: feed P1 + the indicator registry into EVO (P2); honest fitness culls; fascination logs
  each candidate; the best must survive a sealed holdout + the noise control.
- Every output ships JUDGE-READY: numbers keyed (report.py / C06), claims graded S0-S3/OPEN, the
  matched null stated. The non-Claude judge re-derives, never trusts.

STATUS: v0.1, scratch, max-70. Lands to C:\Autotrade\protocols\ when the pen frees. Companion:
EVO_protocol_v0_1.md (full evolution spec). Related standing policy: SPARK (memory), the rebalance
(freeze net-new machinery; data is the binding constraint).
