---
type: facts
date: 2026-12-18T11:01:46Z
generated: { by: claude-code, at: 2026-12-18T11:01:46Z }
verified:
sources:
stale_after: 
---
# Piece wiring map: blocksGHM

workshop/bench/blocksGHM.py maps which pieces write and read which files (ports), per domain block. 'discover' and 'loose' find cut or missing wires; verifyGHM runs 'check'. Open finding 2026-12-18: route.cheapfirst reads route/ladder.json that nothing writes.
