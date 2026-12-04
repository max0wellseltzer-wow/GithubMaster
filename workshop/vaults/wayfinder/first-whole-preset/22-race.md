# 22-race: lean-long against lean-long + budget.fresh honoured, on long tasks

GOAL ANCHOR: "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right,
proven 5 v 5."

type: experiment (OBJECT). status: done 2026-11-25, stopped at 3 pairs of the planned 5 v 5 (reason below).
Session 1 of 4 from handoff `perm handoffs/2026-11-25_0450_012R3Cnd_...four-sessions.md`. Model sonnet, `--arm lean-long`
both arms, `claude -p` through `workshop/bench/benchGHM.py --exam`, graded by each task's own hidden key.

## Verdict, one line

budget.fresh honoured never acted: in 3 pairs (arm B's 21 non-final turn boundaries) its `verdict()` never spoke before the work ended.
On these tasks arm B is arm A, so a 5 v 5 would measure only noise. Bin: UNMEASURABLE-AS-STATED on bench-sized tasks.

## What was built (the harness, proven before any paid run)

| Piece | What | Proof |
|---|---|---|
| `benchGHM.py` `fresh = "budget"` (sheet key) | after each turn, `fresh_says()` runs budget.fresh's own `verdict()` on the lead's requests so far (1h tier when the rows say so). When it speaks: cache.handoff's `ask()` starts a note in `scratch/`, the old session fills it, the next change goes to a NEW `claude -p` session pointed at it. Hop rows carry `fresh_hop` | fake-session test: flat context, 0 hops (correct); growing context, hop, handoff, new session, then resume of the new one (phases 2,4,6 `fresh_hop`) |
| `benchGHM.py` copy fix | a copy made from a worktree got `git init` with no commit: 3 git selftests failed, so the wide task's grade failed even its own reference (`--refs`: 2 faults on `wide-exam.toml` too). Now one commit is made | `--refs` race + wide sheets: fail as committed, pass with reference |
| `benchGHM.py` guard | a stream event whose `message` is a string crashed the context reader | race_gap.py on all 6 runs |
| `long-cloud-exam.toml` | named a stale reference (the old wide-four reference patch, which no longer applied); now `reference/wide-four.patch` | `--keep` on race-cloud: KEEP OK, 0 faults |
| `read-task/race-exam.toml` | the wide task as 4 turns, one change a turn | refs OK |
| `long-task/race-cloud-exam.toml` | long-cloud (10 turns: 4 changes, 3 more, 7 questions... graded 10 checks), window forced 100k | KEEP OK |
| `long-task/race-wide-exam.toml` | the same, no forced window: lean-long's `compact.window` 300k applies | same sheet body |
| `22-loadout/race_price.py` | prices rows at three weightings, counts helpers and hops | `--selftest` RACE PRICE OK (known answer) |
| `22-loadout/race_gap.py` | rent / buy of the rule at every turn boundary (1.00 = it speaks) | matches the bench: 0 hops where every boundary is under 1.00 |

## Results (usage.txt rows 1466-1513; units = input-token equivalents, real tier: 1h writes 2.0, read 0.1)

| Pair | Task, window | Arm A lean-long | Arm B + fresh | Hops | Helpers | Rule's peak rent/buy at a boundary (A / B) |
|---|---|---|---|---|---|---|
| 1 | wide, 4 turns, 100k | RIGHT 398,726 ($0.66) | WRONG 360,403 ($0.60) | 0 | 0 | 0.14 / 0.17 |
| 2 | long-cloud, 10 turns, 100k | RIGHT 470,410 ($0.74) | RIGHT 414,975 ($0.66) | 0 | 0 | 0.32 / 0.19 (compaction at turn 4 resets it to 0) |
| 3 | long-cloud, 10 turns, 300k | RIGHT 473,899 ($0.69) | RIGHT 444,915 ($0.65) | 0 | 0 | A crosses 1.08 at turn 8 (A never acts on it); B 0.99 at its last boundary (turn 9), 1.09 only after turn 10 |

B's WRONG in pair 1 and B's lower cost in every pair are not the lever: the two arms ran the same mechanism (no hop).
They are not the lever (no hop), and their cause is unknown: one run a side, -9.6%, -11.8%, -6.1%. Phase-1 cache writes were about equal (26.7k/25.6k, 40.4k/33.0k,
41.3k/39.6k); B's first turn took 13 / 16 / 20 turns against A's 12 / 22 / 21, so turn count explains pairs 2-3, not pair 1. B ran second every time, so an order
effect is not ruled out (3 of 3; chance alone gives 1 in 8).

Why the rule cannot act here: buy = (2.0 - 0.1) x (first context + 18,000) = about 75k units at a 21k start; rent is
0.1 x the context above that line, per request. A 10-turn sonnet session makes about 50 requests. With the bench's 100k
window, the compaction at turn 4 resets the rent (the rule counts from the last drop) before it passes 0.32. At 300k
the arm-A session crosses 1.00 at turn 8 of 10. The most a hop there could save: the rent of turns 9-10 above the
line, (1.30 - 1.08) x 75k = about 17k units, 3.5% of the run, before the hop's own handoff turn and re-read (about 1 buy).
Net: about 0 or worse. Ski rental only pays on turns well past break-even; these tasks end at break-even.

## Five bins

| Bin | Count | Item |
|---|---|---|
| SAVES-NEW | 0 | |
| SAVES-KNOWN | 0 | |
| COSTS | 0 | |
| UNMEASURABLE-AS-STATED | 1 | budget.fresh honoured on bench long tasks (4 and 10 turns): never acts, so 5 v 5 cannot tell it from lean-long |
| OPEN-WITH-DECIDER | 1 | budget.fresh on a session at least 2x past break-even (roughly 20+ turns at a 300k window): decider below |

Against the anchor: this lever cannot reach -50%. Its ceiling here is about 3.5% gross; its replay on the 144-turn lead
transcript (ticket 22) was -7% at the 1h tier. It is a small tail saver, not a foundation.

## Single point of failure: the meter, stressed under three weightings

| Pair | real (1h 2.0, read 0.1) | all writes 1.25 | read 0.05 |
|---|---|---|---|
| 1 B vs A | -9.6% | -9.9% | -9.8% |
| 2 B vs A | -11.8% | -12.0% | -10.5% |
| 3 B vs A | -6.1% | -6.3% | -5.4% |

The weighting does not move the conclusion: zero hops under every weighting, because the rule is priced at the tier the
rows report (1h, lean-long sets `promptCacheTtl` 1h). With 5m writes (1.25) buy falls to about 45k and rent/buy rises
by about 1.65x (race_gap.py at 1.25): pair 3 would have crossed at turn 5 (A) and 6 (B), pair 2 still not (peak
0.53, then compaction). So the tier is the one
weighting that would make the rule act. Helpers: 0 in every run (counted from `subagents`); this session spent no
helper except the one skeptic. Precision: one run a side certifies nothing past "no hop"; the costs are noise.

## Missing pieces

- brain law files (KERNEL, usage-discovery, goal-drift-detector): `add_repo` was denied on 2026-11-25; loaded 2026-12-03
  (brain 004fd2f4). Nothing above contradicts them. Gate 2: ski rental is a KNOWN lever, so this is KNOWN-REMEASURED.
- The plan meter: weekly use went 94% to 99% during this work (shared with 3 sister sessions), so pairs 4-5 and any
  20-turn run were not started.
- Done after the skeptic: every checked row of a `fresh` question now carries `fresh_check` {speaks, rent_buy, requests}
  (requests 0 = no stream found), so 0 hops is a record. Proven on fakes: rent_buy >= 1 exactly where speaks. The
  3 race pairs ran before it: their ratios come from race_gap.py.
- No bench task is long enough for the rule: the longest (long-cloud) ends at break-even.

## Next decider (one) -- the free half run 2026-12-03: skip the paid run

One pair of a 20-turn sheet (long-cloud plus its 10 late turns repeated on new questions) at the 300k window, when the
weekly plan resets: if B hops and its total is not below A's, the lever is COSTS for sonnet-sized sessions and
budget.fresh's default stays a notice only. Cheaper first (no tokens): replay that rule on real long transcripts from
Max's machine with `split.py`; if under 10% saves there too, skip the paid run.

### Replay result (2026-12-03, no tokens; grade S2: a model, not billed)

Max's machine was not reachable, so the replay ran on the 7 largest transcripts in this container. Defaults: handoff 3,000,
re-read 15,000, write tier read from the rows (all 1h, 2.0x). `split.py --selftest` ok first.

| Transcript | Turns | Peak context | Real cost (units) | Rule's splits | Rule vs real |
|---|---|---|---|---|---|
| this session (d86737b4), the one real long session | 121 | 223,677 | 3,950,205 | 2 | +0% (best fixed S=160k: -3%) |
| race pair 3 arm A (71eb2594) | 45 | 80,848 | 473,899 | 1 | +12% |
| race pair 3 arm B (7aa47d41) | 44 | 77,809 | 444,915 | 1 | +16% |
| 4 other bench runs | 28-50 | under 64k | 323,900-441,285 | 0 | +0% |

Ticket 22's 144-turn lead transcript gave -7%. No transcript reaches -10%. By the rule above: the paid 20-turn pair is
skipped. Pair 3 confirms the prediction made before it was run: a hop at break-even costs (the new session writes its
prefix at 2.0x and carries handoff + re-read in every later turn, with only 2 turns left to recoup).
Bins: OPEN-WITH-DECIDER 1 -> COSTS 1 (at break-even) and TIE 1 (long session). The lever stays a notice only.

Skeptic (haiku, scripts only, 70k tokens): claims 1-4 STAND (the live session had grown to 123 turns by its run, still
-0.0%; the tier is read from the data, not assumed). Claim 5 WEAKENED, not refuted: the -10% line is crossed only at
handoff 0 / re-read 0 (pair 3: -10.8%, -9.6%), an impossible handoff; at 1,000 / 5,000 the best is -5%. With 5m writes
the splits cost +0.5% and +3.4%: the 1h tier is what makes a hop lose. Not priced: work quality after a hop.

## Skeptic (one separate haiku session told to refute; free scripts only, 95k tokens)

| Point | Verdict | Fixed here |
|---|---|---|
| 0 hops true; fresh_says reads the whole session (benchGHM.py turn streams appended, deduped) | STANDS, but WEAKENED: no positive log of a silent check, and a missing transcript path gives a silent False | listed under missing pieces |
| race_gap.py = verdict() (fresh = start + 18,000; speaks at ratio 1.00) | STANDS | |
| 3.5% ceiling (buy 75,210 at start 21,584; 0.22 x 75k = 16.5k of 473,899) | STANDS | |
| "noise" claim | WEAKENED: n=1, B always second, turn counts differ | worded as "not the lever, cause unknown" |
| pair 3 "peak 0.99" for B; "crosses only after the last turn" | REFUTED / WEAKENED: B peaks 1.09 after turn 10; A crossed at 8 | table row rewritten |
| "22 boundaries" | REFUTED: 21 non-final boundaries of arm B | fixed |
| "B fewer turns" in pair 1 | REFUTED: B 13, A 12 | fixed |
| every other number (prices, weightings, peaks, writes, helpers 0) | STANDS, reproduced by race_price.py and race_gap.py | |
| 5m crossings turn 5 / 6 | STANDS (run here as race_gap at 1.25: 1.05 at turn 5, 1.08 at turn 6) | |
