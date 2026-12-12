# Cost per right answer: the 2026-11-28 bench round

What this page holds: which preset (arm) gets a RIGHT answer for the least money, per exam and model.
Rows behind it: `workshop/bench/usage.txt`, rows after 2026-11-28T20:30 with repo `/home/user/GithubMaster`.
Sessions: 37 (round 1) + 92 (round 2) + 8 (re-run after the bench fix). One grade timed out (lean-long, long-cloud).

## 1. Why a new score

`armsGHM.py` and `--odds` rank by mean cost. A cheap WRONG session then reads as a saving.
Score used here: **total cost of an arm's sessions / number of RIGHT sessions**. A session with phases
(`phase` 1..N) counts once: its last row's cumulative cost (resume sheets: the phases summed) and its last verdict.

## 2. Results (Sonnet)

| Exam | Arm | Right | Cost per right | vs bare |
|---|---|---|---|---|
| long-cloud | x-apex | 3/3 | $0.600 | -66% |
| long-cloud | lean-long | 2/2 | $0.854 | -52% |
| long-cloud | z-fuse | 3/3 | $0.902 | -49% |
| long-cloud | z-long-check | 2/3 | $1.188 | -33% |
| long-cloud | lean-bone | 2/3 | $1.297 | -27% |
| long-cloud | bare | 2/3 | $1.786 | 0 |
| wide | x-apex | 3/3 | $0.380 | -35% (vs bare after fix) |
| wide | lean-long | 3/3 | $0.420 | -29% |
| wide | z-fuse | 3/3 | $0.434 | -26% |
| wide | lean-bone | 2/3 | $0.526 | -11% |
| wide | bare, after fix | 3/3 | $0.588 | 0 |
| wide-resume | z-fuse | 2/2 | $0.550 | -70% |
| wide-resume | lean-bone | 1/2 | $0.865 | -53% |
| wide-resume | bare | 1/2 | $1.824 | 0 |
| wide-resume | lean-long | 1/5 (0/2 + 1/3 after fix) | $2.0+ | worse |
| headroom | x-apex | 2/2 | $0.683 | -55% |
| headroom | lean-bone | 2/2 | $0.700 | -54% |
| headroom | z-fuse | 2/2 | $0.765 | -49% |
| headroom | lean-long | 2/2 | $0.862 | -43% |
| headroom | bare | 2/2 | $1.510 | 0 |

## 3. Results (Haiku)

| Exam | Arm | Right | Cost per right | vs bare |
|---|---|---|---|---|
| headroom | lean-long | 3/3 | $0.147 | -80% |
| headroom | z-fuse-5m | 2/3 | $0.154 | -79% |
| headroom | lean-bone | 2/3 | $0.175 | -76% |
| headroom | z-fuse | 2/3 | $0.209 | -72% |
| headroom | bare | 1/3 | $0.737 | 0 |
| recall | z-fuse / lean-bone / x-apex | 15/15 each | $0.003 | -60% to -63% |
| recall | lean-long | 13/15 | $0.004 | -43% |
| recall | s22-all | 12/15 | $0.005 | -34% |
| recall | bare | 13/15 | $0.007 | 0 |
| wide | x-apex, after fix | 2/2 (0/2 before fix) | $0.038 | -65% |
| wide | lean-bone | 2/2 | $0.070 | -36% |
| wide | bare | 2/2 | $0.108 | 0 |
| wide | z-fuse | 1/2 | $0.134 | +24% |

## 4. What the numbers say

1. Every lean arm beats bare on cost per right. Bare is never the cheapest.
2. x-apex is cheapest per right on Sonnet long-cloud, wide and headroom.
3. lean-long fails the resume exam (1 right of 5). The key's error, from `key_fail`: the second session
   never added `presetGHM.where`, so 1 of the 4 tasks was dropped across the handoff. z-fuse: 2/2.
4. z-long-check (lean-long with "run the whole check once") did not help: 2/3, dearer than lean-long.
   The guess that rule 4 caused lean-long's long-task failures is closed.
5. 5-minute cache (z-fuse-5m) = 1-hour cache within noise on short sessions. Closed.
6. Sample sizes are 2-3 sessions per cell. Differences under ~25% are not proven.

## 5. Bench faults found and fixed

| Fault | Effect | Fix |
|---|---|---|
| `hidden_test_wide.py` and 3 long-task sheets globbed `loadout/presets/*.json` (presets moved 2026-11-27, 5a8ae83) | wide, long-cloud, race could not be passed | f82e2cb: `rglob`; two older `def where(` left out of the where key |
| Exam copy hides ~320 tracked files, so git read them as deleted | 57 sessions spent turns on git stash/restore; re-run after fix: Sonnet bare wide 1/3 -> 3/3, Haiku x-apex wide 0/2 -> 2/2 | 26d4d0a: one commit in the copy |
| A key past 1800 s raised `TimeoutExpired` | the whole run lost | 26d4d0a: WRONG, reason kept |
| A WRONG build row kept no reason | failures needed a replay to read | 26d4d0a: `key_fail` on the row (last 400 chars) |

Rows of wide / wide-resume before 26d4d0a ran on the dirty copy: read them as noisier, not wrong.

## 6. Recommendation (not applied; Max decides)

- Sonnet, long or wide work: x-apex.
- Work that is handed to a fresh session: z-fuse, not lean-long.
- Haiku: lean-bone for build work; lean-bone or z-fuse for recall.
- Next round: 5+ sessions per cell on the fixed bench, to prove the x-apex lead.

## 7. How to recompute

Group usage.txt rows by (sheet file, model, arm); split sessions where `phase` resets; per session take the
last cumulative `models` cost and the last `verdict`; cost per right = sum of costs / RIGHT sessions.

## 8. Round 3 (2026-11-29): x-apex against x-apex-live and lean-long, 5 sessions a cell

Asked by Max before x-apex became the default: x-apex cuts AskUserQuestion, WebFetch, WebSearch, Agent, Skill and
plan mode, and runs effort low with a 5-minute cache. `x-apex-live` (`experiments/x/`) is x-apex with those tools
allowed, a 1-hour cache and effort medium. 90 sessions on the fixed bench (26d4d0a); one crashed (`.git/index.lock`, fixed).

| Exam | Model | x-apex | x-apex-live | lean-long |
|---|---|---|---|---|
| headroom | sonnet | 5/5, $0.617 per right | 5/5, $0.924 | 5/5, $0.851 |
| long-cloud | sonnet | 4/5, $0.789 | 4/5, $1.026 | 5/5, $0.847 |
| wide | sonnet | 5/5, $0.305 | 3/5, $0.611 | 5/5, $0.353 |
| wide-resume | sonnet | 1/5, $1.535 | 0/5, none | 2/5, $1.152 |
| wide | haiku | 4/5, $0.046 | 3/5, $0.108 | 1/5, $0.323 |
| recall (5 questions a session) | haiku | 20/25, $0.003 | 20/25, $0.006 | 17/20, $0.004 |

What it says:
1. x-apex-live is dearer than x-apex in every cell (+29% to +135% per right) and never more often right.
   The tools x-apex cuts cost money by being there, and the bench found no task they made right.
2. x-apex is cheapest per right in 4 of 6 cells; lean-long in 2 (long-cloud by 7%, wide-resume).
3. wide-resume fails for every arm (3 of 15 right). In 12 of the 12 failures the key says
   `presetGHM has no attribute 'where'`: the second session never does change 3. Not an arm problem:
   the handoff path itself (what session 1 leaves in scratch/, what session 2 finds) is the next thing to examine.
4. The bench cannot price what those tools give a person who is there (questions, plans, web lookups).

Why x-apex's long-cloud miss: the key's error was `AssertionError: ['.claude/guard.sha256']` (a guard file changed);
x-apex-live's: `--selftests no longer passes`.
