---
date: 2026-12-18
branch: claude/sleepy-ptolemy-clyapa (draft PR max0wellseltzer-wow/GithubMaster#446)
---
# Handoff: burst-control ledger rows 10-14 (14 of Max's 55)

Done (each measured, `workshop/research/2026-12-18_burst-control/LEDGER.md`): `leanp --oneshot` packs a small repo
itself; `leanp --edit --check` tries that one call first by default (-28%, 12/12, LEANP_ONESHOT=0 is the off switch);
route.pool warms the cache with its first helper (-60%); two facts (a leanp start is 2,696 cached tokens;
trim.pointer's limit holds). Sticks: `drive.py --arms auto,leanp,oneshot` on the lace-4 fixtures,
`bench/poolwarm.py`, `bench/cacheprobe.py`.

Open, cheapest first:
1. The fallback has not run for real: all 12 one-call tries passed. Build a fixture the one call cannot fix (over
   3 calls, or a cause it cannot see in 60 KB) and price a miss.
2. fx-twostage is the one fixture where the one call is dearer (+17%): `pytest -x` hides the second bug, so a repair
   call re-sends every file. Try sending only the files the first answer changed plus the new failure.
3. Warm-first elsewhere: fleetGHM's worker pool (Console key, not measurable in a cloud session). Not in bench
   pools: a warm arm against a cold arm would bend the comparison (rejected.jsonl).
4. Retry bursts on a long job (8 to 16 messages): untouched.
5. Max's rulings: RTK hooks are off here (rtk.base); rtk.base in knowing/full/max; the knowing stack's 4,258 B a subagent.
