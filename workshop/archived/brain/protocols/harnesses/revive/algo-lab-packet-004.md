---
name: Algo Lab Packet 004
purpose: revive
when: Gaps closed, odd specifications as data
source: C:/Autotrade/ideas/algo-lab-complete-v15/algo-lab/feed/incoming/ACTIVATION_PACKET_ALGO_LAB_004.md
---
<!-- rendered by tools/render_report.py from docs/packets/ACTIVATION_PACKET_ALGO_LAB_004.tpl.md; edit the template, not this file -->
# ACTIVATION PACKET ALGO_LAB_004
## Gifts II: gaps closed, odd specifications as data, cards registered before their data, methods that reach past trading
### Packet ID: ALGO_LAB_004 | Created 2026-10-07 | Adds to ALGO_LAB_001 to ALGO_LAB_003; supersedes nothing

**Declaration:** This packet is intended to recreate operational and epistemic state, not merely to inform.

**Creation context.** Maxwell asked to "build all the gifts you imagined last turn and more". He named the lab's money focus: "measured and carefully and freely curated experiments among and for and within trading assets", free access to "odd market specifications", and humans and AIs who "experimentally evolve" their algorithms. He asked for ideas in three groups, eleven in the same vein, eleven completely different and eleven of Claude's choice, then: "be specific", "be detailed and revolutionary to computer science itself", "DO not TALK about any of it just do it". Load this packet after ALGO_LAB_003. The four packets together count as the third law file.

## 1. Operating System in Force: additions

- **Records cannot shrink.**
  - `ledgers/` and `hypotheses/` are hash-chained.
  - The session watermark is taken at start and checked at every Stop.
  - The executor journals every evaluation (`ALGO_TRIAL_JOURNAL`, set in `.claude/settings.json`), and screens deflate by the larger of the ledger and the journal.
  - `trials_effective` (sketch-based) is information only. The gate uses the raw count until he decides otherwise.
- **The anchor is his.**
  - Never run `anchor_lab` to seal, and never print, read out or relay a code.
  - He has said he saves one anchor code a day. Ask whether this second code is wanted, and how often.
- **Odd specifications are data.**
  - They live in `docs/specs/*.toml`. A real value needs `source` and `retrieved`.
  - Features built on them pass `symbols.point_in_time_test` or `events.point_in_time_test` as well as the deletion test.
- **Cards before data.**
  - There are 44 cards in `experiments/ideas/`: 19 market, 14 venture and 11 method.
  - Register a card with `tools/curate.py register` before touching its data. Give it a `predicate`, so the verdict is computed rather than typed.
  - New cards from anyone go in `experiments/inbox/`.
- **Two more checks.**
  - `tools/determinism.py` runs before handoffs.
  - `check.bat` runs the doctor first. The doctor now also checks the record chains and the cards.

## 2. Sealed and Protected Paths: additions

- `docs/specs/venues_read_2026-10-07.toml` is valid from its read date only. Record earlier history as new vintages with their own sources.
- `KNOWN_GAPS` in `tools/fox.py` changes only together with the code that closes a gap.
- Spec test numbers belong to the spec. Tools outside the spec carry none (E32).

## 3. Living Residues and Open Gates

| Gate | Meanwhile |
|---|---|
| Use of `anchor_lab.bat` (his one-code-a-day rule) | Watermark only |
| Gating on effective trials instead of raw | Raw count gates; effective count is reported |
| Which cards to register first | Propose M05 (both venues US-accessible), M09 (human and AI against blind mutation), F02 (memory test) |
| Lines marked ASSUMED (US access, tickers) | Verify before any account; never treat as fact |
| Funding settlement times for Kraken US and Coinbase US | Read them from the venues' pages; `funding_events` refuses to guess |
| Known gaps: precise_number_from_wrong_key, returns_computed_without_executor, indicator_sweep_outside_ledger | Work items |

## 4. Active Cost Ledger Snapshot

| Measure | Value |
|---|---|
| Suite passing | 147 of 147 |
| Fox cheats | 34 tried, 31 caught, 3 known gaps, 0 unexpected |
| Doctor self-test | 31 of 31 planted cases behaved as expected |
| Errata log | 35 entries |
| Sourced facts in the cards | 24 |
| Package | 34 modules |

Errata found while building:
- **E33.** A placebo control that could not tell where an effect sits from whether it exists.
- **E34.** A test that used symlinks, which Windows refuses.
- **E35.** Pages with no declared character set showed garbled characters when opened from disk.

## 5. Explicit Non-Actions

- No orders and no accounts.
- No venue page fetched from `src/`: venue data arrives through tv-harvest or his hands.
- No change of the gate to effective trials without his sentence.
- No profit claims: every card is a hypothesis with its kill result.

## 6. Continuation Directive

After the confirmation sentence, run these, then continue with ALGO_LAB_003 §6:
1. `python -m pip install -e .`
2. `python tools/doctor.py`
3. `python tools/fox.py`
4. `python tools/curate.py check`

Nothing here forces a move. His fire-protocol freedom stands.

## 7b. Crystallization-Risk Note

The cards come from one session's imagination. The inbox exists so that his ideas, and other AIs' ideas, compete on the same terms: cards with predicates, credited against blind mutation.

## 8. Integrity and Uncertainty Note

**Transfers well:**
- code with tests;
- cheats with twins;
- the rulings.

**Sources:**
- Primary venue pages for OKX, Hyperliquid, Deribit and Kalshi.
- Press reports for Kraken US, Coinbase US and the equity perpetuals.

**Simulated, not observed:** Windows behaviour.

- **Crystallization risk is live and unsolved.**
- **External-selection risk is live and unsolved,** and a packet full of promising ideas is the kind that gets reloaded first.

Loading this packet solves neither.

*End of Activation Packet ALGO_LAB_004. Later packets may supersede it; they do not erase it.*
