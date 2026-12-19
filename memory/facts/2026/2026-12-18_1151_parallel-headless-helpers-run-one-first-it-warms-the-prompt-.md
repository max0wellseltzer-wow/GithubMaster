---
type: facts
date: 2026-12-18T11:51:20Z
generated: { by: claude-code, at: 2026-12-18T11:51:20Z }
verified:
sources:
stale_after: 
---
# Parallel headless helpers: run one first, it warms the prompt cache

2026-12-18: helpers started together each write the shared prompt start to the cache; after one has written it the rest read it at a tenth. route.pool now runs the first helper alone (3+ folders): 4 haiku helpers on a cold 20 KB brief $0.0064 -> $0.0026 (-60%), 1 to 2 s slower (bench/poolwarm.py in workshop/research/2026-12-18_burst-control). A leanp start is 2,696 tokens: 2,071 shared across repos, 623 per repo; cold $0.00054, warm $0.00003 (bench/cacheprobe.py). Not yet applied to other fan-outs (bench arms, fleetGHM).
