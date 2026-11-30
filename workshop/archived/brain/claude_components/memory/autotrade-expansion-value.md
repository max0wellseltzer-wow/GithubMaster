---
name: autotrade-expansion-value
description: "What's of value in the algo-lab expansion kit (v15) and where it fits — venture gold, method disciplines, lab modules"
metadata:
  node_type: memory
  type: reference
  originSessionId: 085faced-8dfd-45cc-835a-204df9b7a37a
  modified: 2026-10-07T14:44:47.007Z
---

The algo-lab expansion kit, latest = **algo-lab-complete-v15.zip** in `C:\Users\Max\Downloads` (v10-v14 in `C:\Autotrade\ideas`, synced from Max's phone 2026-10-07). Described by ACTIVATION_PACKET_ALGO_LAB_005.md (Downloads) + money_ideas_v2.md (Downloads, the 80-card deck). Inventoried 2026-10-07 (extracted to an isolated scratch dir, read-only): 268 files, 40 `algo_lab` modules, 17 tools, 19 test files / 205 test funcs; CLEAN — no setup.py (no install-time code), no destructive/network calls in src. Packet 005 claims 160 tests, 38 modules, 80 cards (39 market / 27 venture / 14 method). It is UNTRUSTED foreign code: land only via FEED_A (rehearse -> tests -> pen), isolated extract, read before run, `-I`; never dump into C:\Autotrade. Landing the lab is autotrade-83's lane — coordinate.

**VENTURE GOLD (stdlib-only, copy-anywhere, NO lab dependency — the immediately-usable value for the "sell the rigor" money push; packet §5: ventures are Max's to START, I only build the artifacts):**
- `tools/portable/foxkit.py` — Cheat/run: prove your checks can fail (cheat + clean twin + known-gap ledger). Powers V03 (fox-audits of AI-written codebases) and V13 (AI-coding-agent honesty benchmark).
- `tools/portable/keyed.py` — every number in a write-up keyed to a data file by address; `check`/`render`. The "no number from memory" discipline. Powers V17 (keyed backtest-autopsy reports), V06/V19.
- `tools/portable/blind.py` — seal/unseal blind judging, key kept out until scores are in. Powers V05 (blind-eval-for-hire), V04 (protocol kit).
- V08 = publish these three as an open repo + sponsor button; its own test proves no lab dependency.

**METHOD DISCIPLINES (cards C01-C14) — converge with our tv-tests (finder_fox, sensitivity, evaluate):** C01/C02 forking-paths accounting + effective-trials = family-wide deflation (our #1 blind spot); C03 vintage/point-in-time deletion test; C04 mutation-on-guards = fox; C05 anchored append-only; C06 keyed reports; C07 sealed predicates; C08 blind-mutation credit; C09 placement controls; C10 determinism; C11 calibrated selection; C12 sequential p-values; C13 p-value validity audit = finder_fox.calibrate; C14 novelty-as-information.

**LAB MODULES (40, the trading-research engine — DATA-GATED, autotrade-83's landing lane):** carry, calibration, oddities, events, symbols, strategy_lab, indicator_lab, credit, hypotheses, scenarios, risk_gate, ruin, synth, anonymize, sequential, select, wfe, folds, holdout, fracdiff, regimes, campaign, executor, ledger, breakeven, controls, stats, signal, strategies, streaming, data_csv, causality, claims, text_guard, metrics, manifest, indicators, demo. Most M/F money cards need data we DON'T have (1-min bars, funding histories, OKX/Hyperliquid/Deribit/Coinbase/Kalshi multi-venue, prediction-market, point-in-time universe with delisted coins) + tv-harvest collectors + Max venue/budget decisions.

**FAMILY-PBO good news (2026-10-07):** the trend N-sweep survives family-wide selection via CSCV (experiments/.. + scratch prototype): ETH PBO 0.228 (ROBUST), BTC 0.384 (borderline) — both < 0.5, so our one positive finding (trend-following drawdown control) is NOT an N-selection artifact. Related: [[autotrade-strategy-state]], [[finders-discipline]], [[autotrade-system]].

**SECURITY:** `C:\Users\Max\Downloads\Atomic Mail Seed Phrase.txt` is a plaintext wallet seed phrase — flagged to Max as a serious risk (Downloads syncs to phone/cloud); never open or echo it.
