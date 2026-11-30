---
name: live-preflight
description: The read-only go-live checklist for tv-exec before broker = "alpaca-live" (D191: real money is two steps, Max's live keys on this PC and the code lock lifted on his explicit word) - every money limit set in limits.toml and compared with the D173 template (a live broker always uses these, never [paper]), exec.toml tier and broker (a live broker sends from any tier but research), trading_plans.toml loading with no problems and the named plan not research, plan slices next to live_capital, the code lock read from tv_core.capability (place_real_order is sealed), ALPACA_LIVE_KEY_ID and ALPACA_LIVE_SECRET present in Max's user environment (presence only, values never read out), no KILL file, no HALT without a later RESTART, the audit chain verifying hash by hash, and the paper record so far with the filled-trade power sentence (information only) - each GO / NO-GO / WARN with evidence and one verdict. Use this whenever Max says go live, real money, switch the broker, lift the lock, asks what still blocks live trading, or before editing exec.toml; run it again after each fix. Pairs with paper-only, limit-headroom, exec-daybook, paper-live-drift and max-inbox (for the items only Max's hands can clear).
---

# live-preflight

tv-exec's gates refuse one order at a time, at send time, with one code. Before the first live order there is a
better moment to look: the whole setup, read-only, as a list. Each item here is a thing a gate would refuse later or a
rule D173/D191 writes down (the dollar limits set; the code lock; the live keys), checked now.

D191 (Max 2026-10-26) took out the paper-weeks step, the live tiers and the grantable exec_send_live capability.
Two things stand between paper and real money: Max puts the live keys on this PC himself, and the sealed
place_real_order comes off only with his explicit word (a code change in tv_core.capability).

## The tool (ships with this skill)

`preflight.py` - pure stdlib plus the sibling reader exec-daybook/execchain.py; imports tv_core (capability, chain,
tradeplan) and exec.power from the real repos when they are on the machine; selftest 17/17 (fakes for every probe):

```
python preflight.py --plan wide-index-net                     # C:/Autotrade/tv-exec and C:/Autotrade/trading_plans.toml
python preflight.py --exec-dir DIR --plans FILE --root ROOT --as-of 2026-11-18 --json
python preflight.py --selftest
```

Items and what clears them:
- LIMITS - limits.toml with every money limit set (NO-GO on LIMITS_UNSET); a WARN names any value that differs from
  the D173 template, which is fine when Max changed it. A leftover paper_weeks key is a WARN (tv-exec ignores it).
- TIERS - exec.toml: an unknown tier, or alpaca-live with tier research, is NO-GO; alpaca-live with any other tier is
  GO; a paper broker is a WARN that says going live means broker = "alpaca-live".
- PLAN BOOK - tv_core.tradeplan.problems must be empty; the named plan must exist and not be research; a plan slice
  bigger than live_capital is a WARN (with a live broker the D173 dollar limits bind first).
- CODE LOCK - `tv_core.capability.allowed("tv-exec", "place_real_order")`. Sealed today; NO-GO until Max's word.
- KEYS - ALPACA_LIVE_KEY_ID / ALPACA_LIVE_SECRET in the user environment (`setx`). Only presence is reported.
- SWITCHES - no data/KILL; no HALT without a RESTART after it (Max restarts with a note).
- CHAIN - tv_core.chain.read_verified on data/audit.chain.jsonl (no lock, no touch).
- PAPER - weeks since the first paper fill and the filled-trade count with exec.power's detectable-effect sentence
  (a WARN under 30). Information only: never a NO-GO since D191.

Real run 2026-10-26 (`--plan paper-spread`, a name no longer in the book): NO-GO with 3 items - no plan by that name,
CODE LOCK on (place_real_order sealed), live keys UNSET. GO: limits set as D173, the book loads clean (10 plans,
$100000), kill switch off, no halt, 21 chain entries verify, 0.7 weeks of paper since 2026-10-21. WARN: broker
alpaca-paper, all 10 slices exceed live_capital $100, 5 filled trades.

## Uses and limits

- Read-only and secret-safe by construction: it never opens a broker connection, never writes, and the key probe
  returns booleans. Do not "improve" it to print a key's first characters.
- GO is not an instruction. It means nothing on this list blocks; switching the broker is Max's decision.
- The paper record starts at the first fill on the chain, not at the first intent, and does not check that the
  paper strategy is the one going live - paper-live-drift and the daybook do that.
- Alpaca is the only live broker tv-exec knows; when a second broker lands, add its key names here.
- Items only Max's hands can clear (setx, the lock, the broker switch) belong in a decision menu, not in a report
  that reads like a to-do list for Claude.
