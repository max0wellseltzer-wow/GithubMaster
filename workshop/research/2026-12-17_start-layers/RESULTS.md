# Results: start layers and the default preset (runs 2026-12-17/18)

The rules were fixed in `PREREGISTERED.md` before any result was seen. Rows: `heldout/rows.jsonl`,
`heldout/rows-hard.jsonl` (one run excluded, see `heldout/EXCLUDED.json`), `swe/rows.jsonl`, `swe/reports/*.json`
(the official SWE-bench Docker harness), and `startctx.jsonl`.

## 1. Start tokens (first request, haiku, held-out repo)

| Arm | Start tokens |
|---|---|
| bare | 20,888 |
| soup-champion | 21,127 |
| spark-long | 20,935 |
| x-apex | 11,125 |
| lean-long | 10,476 |
| sure-quality | 10,956 |
| lean-bone | 7,372 |
| lean-bone:atlas:ledger:proof (= bone-layers) | 8,883 |
| bare:slim:noagent | 6,164 |
| bare:skel | 21,105 (the output style alone saves nothing) |

The two arms that were the default (soup-champion, spark-long) start no smaller than bare.

## 2. Held-out memory exam (tally, three sessions split like /clear, haiku, 3 runs, 9 code-graded checks)

The owner's rulings are given only in session 1. One of them corrects itself, and two contradict the README.
Sessions 2 and 3 must act on them.

| Arm | Checks per run | Billed tokens a task | $ a task |
|---|---|---|---|
| **lean-bone:atlas:ledger:proof** | **9, 9, 9** | **512k** | $0.027 |
| bare | 9, 9, 9 | 1,097k | $0.035 |
| soup-champion | 9, 9, 9 | 1,108k | $0.037 |
| spark-long | 9, 9, 9 | 934k | $0.034 |
| bare:slim:ledger | 9, 9, 9 | 758k | $0.035 |
| bare:slim | 9, 9, 8 | 643k | $0.029 |
| lean-bone | 9, 9, 7 | 356k | $0.021 |
| x-apex | 7, 7, 7 | 342k | $0.016 |

The two-session version (sonnet, 2 rounds) put every arm at 8/8. That is a ceiling, so the exam was made harder.

## 3. SWE-bench Verified (10 seeded instances, sonnet, one run per arm, official harness)

| Arm | Resolved | $ a task | Paired cost vs bare (geo mean) | vs bare, per instance |
|---|---|---|---|---|
| bare | 5/10 | $0.080 | x1.00 | |
| spark-long | 5/10 | $0.089 | x1.15 | +0 / -0 |
| x-apex | 5/10 | $0.064 | x0.72 (cheaper on 9/10) | +0 / -0 |
| lean-bone | 4/10 | $0.048 | x0.59 (cheaper on 10/10) | +0 / -1 |
| soup-champion | 4/10 | $0.089 | x1.07 | +0 / -1 |
| lean-bone:atlas:ledger:proof | 3/10 | $0.063 | x0.80 | +0 / -2 |

The pre-registered rule for this bench: only a gap of 3 or more resolved tasks counts as a finding. No gap reaches
3, so SWE does not separate the arms on quality. On cost it does: lean-bone and x-apex are cheaper on nearly every
instance.

Grading note: the harness needs the `SWE-bench/SWE-bench_Verified` dataset, which carries the image and eval-script
fields. `princeton-nlp/...` does not have them. Two instances first errored on a Docker Hub 429 and were graded
after a later pull.

## 4. Predictions, scored

| Prediction | Verdict |
|---|---|
| x-apex cheapest per session, loses on the memory exam | RIGHT: 7, 7, 7. Its session 3 quits after 2–5 turns. |
| soup-champion about bare on quality, modest saving, nothing for memory | HALF: bare's quality, but no saving (x1.07 SWE, 1.01x tokens on tally) |
| spark-long best existing preset on memory, costs more than lean-bone | RIGHT on cost. Tied on memory (bare and soup-champion also 9/9). |
| lean-bone cheapest quality-preserving arm on SWE | RIGHT on cost (x0.59). Quality within noise (4 vs 5). |
| a ledger raises memory checks | RIGHT where there was room: lean-bone 9, 9, 7 became 9, 9, 9, and bare:slim 9, 9, 8 became 9, 9, 9 |
| the layered arm is highest quality overall | WRONG as worded. It is tied best on memory at the lowest tokens of any perfect arm; on SWE it was lowest (inside noise). |

## 4b. GHM's own proof (`soupGHM.py proven bone-layers`, 2026-12-18)

headroom-exam, haiku: 6 runs, all RIGHT, at 0.612x bare's cost a run (bare: 21 runs in the same cell), with RIGHT
share 28.6 points above bare's. PROVEN: this meets the bar everywhereGHM's checkup sets for a default.
The pieces those 6 runs were made on (their own rows in `workshop/bench/usage.d/`):

pieces_sha: bone-layers 7daddac8d070

## 5. Decision

The default becomes `bone-layers` (`loadout/presets/use/bone-layers.json`, which is lean-bone plus `start.layers`).
It is the only arm that scored perfectly on the held-out multi-session exam at under bare's cost: 0.47x bare's tokens,
and 0.46x soup-champion's. Its start is 8.9k tokens, against 21.1k for soup-champion.

soup-champion, the previous default, won nowhere. It cost bare's tokens or more, and its start was no smaller.

Open: SWE leans against the layered arm (3 vs 5), though inside the noise band. The next bench to buy is a
second SWE round on the same 10 instances for bone-layers, lean-bone and bare (`swe/swe_arms.py`, flow
`crown-default`). If bone-layers stays 2 or more behind bare, the default should fall back to lean-bone plus the
ledger layer only (`start.layers --with ledger`).

## 6. Second round, 2026-12-18: the ledger alone (`bone-ledger`)

The question: do atlas and proof earn their roughly 1.4k start tokens? The test paired `bone-ledger` (lean-bone plus
the ledger) with the shipped `bone-layers` piece, and ran GHM's own proof.

| Arm | Three-session exam (haiku, 3 rounds) | $ a task | GHM proof, headroom haiku (6 runs) |
|---|---|---|---|
| bone-ledger | 7, 9, 7 | $0.022 | 6/6 RIGHT, 0.53x bare |
| bone-layers (shipped piece) | 7, 9, 7 | $0.029 | 6/6 RIGHT, 0.61x bare |

Every run with 7 fails the same two checks: R5 (old_total) and R6 (readme). These are changes 4 and 5. Session 3
ran 3 to 7 turns and stopped before doing them, even though the ledger hook fired in every session (its text is in
every transcript). The pilot's 9, 9, 9 for the hybrid arm did not hold over these three more runs. Same layer text,
so most likely that was run noise.

Decision: `bone-ledger` is the default. It matches on quality and costs less on both benches. Atlas and proof did not
pay their rent here.

Next: a `finish` layer for the session-3 quit. A resumed session finishes every open item it finds before it stops.
Arm `bone-finish`, paired with bone-ledger.

## 7. The finish layer (`bone-finish`): null result, 2026-12-18

`bone-finish` adds a `finish` layer to `bone-ledger`: a session that resumes work finishes every open item it finds
before it stops. The aim was the session-3 early stop behind R5/R6. Paired runs (three-session exam, haiku), with
the 6.x runs included:

| Arm | Runs (checks of 9) | Perfect | $ a task | Tokens a task |
|---|---|---|---|---|
| bone-finish | 9, 9, 7, 9, 7 | 3 of 5 (60%) | $0.026 | 421k |
| bone-ledger | 7, 9, 7, 9, 7, 9, 9 | 4 of 7 (57%) | $0.024 | 427k |

No answer-key reads (KEY-7Q4 canary). The difference is inside noise, and the layer costs about 10% more, so it is
not promoted. The planned sixth run could not have made the margin clear, so it was dropped. A container restart
had killed the bench mid-round more than once.

What remains true: on this exam, about 4 runs in 10 drop R5 and R6 whatever the start context, because haiku's session
3 stops after a few turns. The next lever to test is not more start text. Try a Stop-hook check that refuses to end
a resumed session while the ledger has open items. That is a hook acting, not a line asking.
