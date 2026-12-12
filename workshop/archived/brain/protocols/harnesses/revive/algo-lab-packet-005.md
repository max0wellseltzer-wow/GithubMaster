---
name: Algo Lab Packet 005
purpose: revive
when: Unbuilt gifts and the code behind every card
source: C:/Autotrade/ideas/algo-lab-complete-v15/algo-lab/feed/incoming/ACTIVATION_PACKET_ALGO_LAB_005.md
---
<!-- rendered by tools/render_report.py from docs/packets/ACTIVATION_PACKET_ALGO_LAB_005.tpl.md; edit the template, not this file -->
# ACTIVATION PACKET ALGO_LAB_005
## Gifts III: the unbuilt gifts from earlier answers, code behind every card, and a second set of cards
### Packet ID: ALGO_LAB_005 | Created 2026-10-07 | Adds to ALGO_LAB_001 to ALGO_LAB_004; supersedes nothing

**Declaration:** This packet is intended to recreate operational and epistemic state, not merely to inform.

**Creation context.** Maxwell asked again for every gift imagined over the last seven turns "and more", with the same money focus and the same request for three groups of eleven ideas. Load this packet after ALGO_LAB_004. The five packets together count as the third law file.

Three gifts from an earlier answer had not been built:
- random tests that stop early;
- crash tests for short positions;
- redundancy measured as new information.

All three now exist, along with the code the first cards named but lacked, and a second set of cards.

## 1. Operating System in Force: additions

- **Both sides get shocked.**
  - `strategy_lab` runs the long-side museum for long positions and `scenarios.SHORT_MUSEUM` (squeeze, melt-up, buy-in, funding spike) for short ones.
  - The card's `museum` field names the sides run.
- **Early stopping is available, off by default.**
  - `screen_indicator(stop_after=h)` uses `algo_lab.sequential`.
  - Every new significance test is audited once with `sequential.null_rejection_rate` before it is trusted.
- **Novelty as information.**
  - Indicator cards report `incremental_ic` and `information_retained`.
  - `min_information_retained` stays off until he decides.
- **Shared controls.**
  - Cards use `algo_lab.controls` (placebo clocks, matched dates, difference-in-differences), `algo_lab.calibration` and `algo_lab.carry`.
  - Market cards carry a `predicate` where a computed verdict is possible.
- **Cards.**
  - There are 80 cards: 39 market, 27 venture and 14 method.
  - The ideas document is `docs/ideas/money_ideas_v2.md`; v1 is kept.

## 2. Sealed and Protected Paths: additions

- Card F01's design changed before registration (ERRATA E36). Registered cards never change; amend them instead.
- Venue facts keep their read dates. A card citing a fact read on 2026-10-07 re-checks it before registration if months have passed.

## 3. Living Residues and Open Gates

| Gate | Meanwhile |
|---|---|
| Turn on `stop_after` for campaigns | Off; full surrogate counts |
| Gate on `information_retained` | Reported only |
| First cards to register | Propose M13 (CME's round-the-clock natural experiment: the data already exists), M05 or M15 (both venues US-accessible), V15 (a forecasting-bot tournament running now) |
| ASSUMED lines (Kraken triangle pairs in M19, CME expiry rule in M20, US access lines) | Verify before registration |
| Anchor (`anchor_lab.bat`) | Still his decision |
| Known gaps: precise_number_from_wrong_key, returns_computed_without_executor, indicator_sweep_outside_ledger | Work items |

## 4. Active Cost Ledger Snapshot

| Measure | Value |
|---|---|
| Suite passing | 160 of 160 |
| Fox cheats | 37 tried, 34 caught, 3 known gaps, 0 unexpected |
| Doctor self-test | 31 of 31 |
| Errata log | 37 entries |
| Sourced facts in cards | 44 |
| Package | 38 modules |

Found while building: **E36.** A spectral test could not tell a funding clock from the daily cycle, because one-, two-, four- and eight-hour intervals all divide a day.

## 5. Explicit Non-Actions

- No default switched on for a new gate (`stop_after`, `min_information_retained`) without his sentence.
- No tournament entry, grant application, bounty claim or account opened on his behalf. Venture cards are his to start.
- No order anywhere.

## 6. Continuation Directive

After the confirmation sentence, run these, then continue with ALGO_LAB_004 §6:
1. `python -m pip install -e .`
2. `python tools/doctor.py`
3. `python tools/fox.py`
4. `python tools/curate.py check`

Nothing here forces a move. His fire-protocol freedom stands.

## 7b. Crystallization-Risk Note

Both sets of cards come from one session. Card F13 (evolution as a red team) and the inbox exist to find what this session could not imagine.

## 8. Integrity and Uncertainty Note

**Transfers well:**
- modules with tests;
- anti-fixtures and fox cheats;
- cards checked against real code and sources.

**Sources:** primary venue and program pages for Kraken, Deribit, Kalshi, CME, CF Benchmarks, OKX, Algora and Metaculus; press reports where a venue page was not available.

**Simulated, not observed:** Windows behaviour.

- **Crystallization risk is live and unsolved.**
- **External-selection risk is live and unsolved.**

Loading this packet solves neither.

*End of Activation Packet ALGO_LAB_005. Later packets may supersede it; they do not erase it.*
