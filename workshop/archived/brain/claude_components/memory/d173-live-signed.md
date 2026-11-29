---
name: d173-live-signed
description: "2026-10-21 Max signed PLAN.md §16 (D173): D22 is superseded; live trading in his own accounts through tv-exec only, inside the §16 limits; D172 keeps MT5/MetaEditor/MCP features on"
metadata:
  node_type: memory
  type: project
  originSessionId: cd78402b-8302-43eb-9056-23959be991f5
  modified: 2026-10-21T18:18:08.166Z
---

On 2026-10-21 Max signed plans/PLAN.md §16 as D173 (root db62b38; phase row 7 DONE in 1d085ab). His words: "I sign §16:
automated live trading is allowed in my own accounts through tv-exec."

It supersedes D15, D22, D51, D101 and design rule B1 (per §16.1). The limits are $50/$200/$500/$25/$100 with N=4.
LIVE-TINY is $100 of real money, once Max hands over a trading plan.

D172 (the same day): D22 never applied to MCPs, MT5 or MetaEditor, and those features are never to be switched off.

**Why:** older notes (CLAUDE.md's "three limits", design rules, ground truth) still say "no real orders until §16 is
signed". That gate is now passed.
**How to apply:** real orders go only through tv-exec and only within the §16 limits; read §16 before anything that
touches money. The Kraken ban (D74(c)) and the TradingView automation ban (D1) still stand. Verify against
DECISIONS.md before acting.
Related: [[autotrade-ground-truth]] [[design-rules-v3]]
