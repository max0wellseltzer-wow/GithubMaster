type: analysis
status: open 2026-12-05 (the ablation run was refused by the bench's plan stop; nothing paid)
blocked-by: the plan's 7-day window (94% on 2026-12-05, the bench starts no arm over 70%)
files: `workshop/bench/splitGHM.py` (new), rows of ticket 43 in `workshop/bench/usage.txt`

# 47: where lean-long pays more than lean-bone

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

## The question

Ticket 43 (sonnet, `long-cloud-exam.toml e421333d6a2b`, 5 runs an arm): lean-long $0.810 a run, lean-bone $0.720,
bare $1.046. lean-long is the preset the README names for long work. Where does its extra $0.09 go? At $0, from the
250 rows already in usage.txt (2026-12-04, repo `f-proof`).

Note: a run here is **10 rows**, not 11 (phases 1 to 10, one row each; 25 runs x 10 = 250 rows, counted below).
"Turn" in this ticket means one of those phases: one prompt of the session.

## The tool

`workshop/bench/splitGHM.py`: arms x turns x token kinds (input, cache write, cache read, output), mean [min-max]
over the runs, from the rows of one sheet label and model, and `--gap A B`. No existing tool did it: receiptsGHM
(piece standing), x22GHM (whole runs of x22 arms), atlasGHM (the page), powerGHM (sample sizes) all read whole runs.
It imports `x22GHM.runs_of` and budget.bill's `cost()` and `prices.json`. Every one of the 250 rows prices to its own
`cost_list_usd` (largest gap 0.0000), so the split adds up. Selftest: 12 checks; four planted mutations each fail it
(cache lifetimes priced as one, repo filter removed, PARTS judged by the mean, an unpriced model priced at zero).

    python -B workshop/bench/splitGHM.py --sheet "long-cloud-exam.toml e421333d6a2b" --model sonnet --repo f-proof --day 2026-12-04 --gap lean-long lean-bone
    python -B workshop/bench/splitGHM.py ... --arms lean-long,lean-skeleton --gap lean-long lean-skeleton
    python -B workshop/bench/splitGHM.py ... --arms lean-long,lean-bone --gap lean-long lean-bone --tokens

## Results

lean-long minus lean-bone, dollars a run, means of 5 runs each (`--gap lean-long lean-bone`):

| turn | input | cache write | cache read | output | turn total | runs |
|---|---|---|---|---|---|---|
| 1 | +0.000 | +0.015 | +0.021 | +0.013 | **+0.048** | overlap |
| 2 | +0.008 | +0.035 | +0.008 | +0.033 | **+0.084** | overlap |
| 3-5 | 0 | +0.014 | -0.012 | +0.005 | +0.007 | overlap |
| 6-8 | -0.005 | -0.020 | +0.005 | -0.033 | -0.054 | overlap |
| 9-10 | 0 | -0.003 | +0.008 | 0 | +0.005 | overlap |
| run | +0.002 | +0.040 | +0.031 | +0.018 | **+0.091** | overlap |

(rows 3-5, 6-8 and 9-10 are sums of the tool's per-turn lines.) Against lean-skeleton the shape is the same: turn 1
+0.060, turn 2 +0.062, run +0.088. In tokens, the run gap to lean-bone is +324k, of which +311k is cache read and
+207k of that in turn 1 (`--tokens`).

Per arm, what the gap rests on (from the rows and the per-run transcripts the rows name):

| arm | run $ (min-max) | turn of the one compaction, per run | tool calls turn 1 | output tokens turn 1 (k) | prompt at end of turn 1 (k tokens) | session start (tokens) |
|---|---|---|---|---|---|---|
| lean-long | 0.677-0.908 | 2 2 2 2 4 | 22-28 | 9.9-11.8 | 55.2-61.1 | 20,302-20,316 |
| lean-short | 0.560-0.778 | 2 2 2 4 5 | 25-32 | 9.3-12.1 | 54.2-61.2 | 20,302-20,316 |
| lean-skeleton | 0.691-0.745 | 2 3 4 6 8 | 21-24 | 8.3-10.2 | 49.7-56.1 | 19,811-19,825 |
| lean-bone | 0.688-0.757 | 4 6 7 7 8 | 22-25 | 8.6-10.1 | 46.9-52.8 | 17,116-17,129 |
| bare | 0.925-1.328 | 1 (all 5; 11 in all) | 17-40 | - | compacts in turn 1 | 36,068-36,069 |

Every lean run compacts exactly once, at the same line (the sheet sets `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000`;
every transcript says window 80,000, threshold 67,000). After it the prompt is back to 24-27k in every lean arm, so
compact.indra does not make lean-long's summary bigger (lean-long 24.3-26.3k after, lean-skeleton 24.7-26.9k).
A compacting turn costs about $0.09-0.10 above the same turn without one, in every arm (bare 0.086, bone 0.089,
skeleton 0.098, short 0.099, long 0.105 mean).

Start of session: `benchGHM.py --startgate` gives the presets' own files: lean-long 1,139 bytes, lean-bone 1,515,
lean-skeleton 1,497, lean-short 1,515 (all hook output). The real first request (transcripts) is lean-long 20,302
tokens, lean-skeleton 19,811, lean-bone 17,116, bare 36,069. lean-long's +3.2k start over lean-bone is the Task tool
and two agent entries (apex-reader, apex-worker); priced over ~50 requests a run it is under $0.02 of cache read.

Pieces (loadout/presets/use/*.json):
- lean-long has, lean-bone lacks: compact.indra, subagents.base, subagents.lean, run.lean, tools.core with agents
  (bone: `--no-agents`), plugins.lean with five `--off`; settings `outputStyle: Concise`, `skillListingBudgetFraction`
  0.001 (bone 0.03); env CLAUDE_CODE_SUBAGENT_MODEL/EFFORT.
- lean-bone has, lean-long lacks: skills.skeleton (the Skeleton output style, `outputStyle: Skeleton`).
- lean-skeleton sits between: it has subagents.base and the Task tool like lean-long, and skills.skeleton like
  lean-bone, and costs what lean-bone costs ($0.720). So the Task tool and subagents.base are not where the $0.09 is.

## What is a result and what is a lead

- **Result (arithmetic on 5 v 5 rows):** the whole gap is in turns 1 and 2 (+$0.132); turns 3 to 10 give back
  about $0.04 (-0.042 from the rounded lines). By kind: cache write +$0.040, cache read +$0.031, output +$0.018, input +$0.002. No single turn parts
  (every turn overlaps), and the run totals overlap too (lean-long 0.677-0.908, lean-bone 0.688-0.757): ticket 43's
  difference is a difference of means, not a receipt.
- **Result:** lean-long ends turn 1 with a bigger prompt than lean-bone in every run (55.2-61.1k against 46.9-52.8k,
  ranges apart), so in 4 runs of 5 it crosses the 67k compaction line inside turn 2, the turn with the most work after
  turn 1. lean-bone never does (its compaction falls in turns 4-8).
- **Lead (3 runs on one side, two presets pooled):** a run that compacts inside turn 2 costs more. In the Concise arms (lean-long and
  lean-short), the 7 runs that compacted in turn 2 cost 0.719-0.908; the 3 that compacted in turn 4 or 5 cost
  0.560-0.677. Turn 2 of a compacting lean-long run made 8-12 tool calls, the non-compacting one 4.
- **Lead:** the faster growth in turn 1 goes with the output style, not with any piece lean-long holds alone. The two
  Concise arms make 22-32 tool calls and 9.3-12.1k output tokens in turn 1; the two Skeleton arms 21-25 and 8.3-10.2k.
  skills.skeleton's own docstring measured the same direction on haiku (turns 3.6 -> 2.5).

## The 1 to 3 pieces most likely to carry it

1. **skills.skeleton, missing from lean-long** (Concise style in its place). Evidence: the family split above; the
   gap is in turns 1-2 where the work is; lean-skeleton (Task tool and subagents.base kept, Skeleton style) costs the
   same as lean-bone. Proof: lean-long with skills.skeleton added, 5 runs on this sheet against today's 5 lean-long
   rows. The bench's arms can only drop a piece (`preset~piece`), so this needs a preset (an experiment copy of
   lean-long plus skills.skeleton) or an add syntax in the bench: Max's call.
2. **compact.indra** (lean-long only). It is the one lean-long-only piece that runs code in these sessions (a
   PreCompact hook, once a run). Evidence against it carrying much: it cannot act in turn 1, where $0.048 of the gap is,
   and the summaries it shapes are no bigger; the compacting-turn premium is $0.105 for lean-long against $0.089 for
   lean-bone (about $0.016 a run, ranges overlap). Ticket 26 found it saves 19% on a task that compacts 5-9 times.
   Proof: 3 runs of `lean-long~compact.indra` against today's 5 lean-long rows. **Tried here and refused** (below).
3. **subagents.lean** (lean-long only): two agent entries in every request, and workflow step 3 names them. No helper
   was started in any of the 25 runs (subagents 0), so it can act only through start size, bounded under $0.02 a run
   with the Task tool's whole share. Proof: `lean-long~subagents.lean`, 3 runs. Lowest prior of the three.

## The ablation that was not run

`benchGHM.py --exam . --questions .../long-task/long-cloud-exam.toml --model sonnet --arm 'lean-long~compact.indra'`
was started once (keeper first: `KEEP OK (long-cloud-exam.toml: 0 faults)`). The bench refused it before any arm:
"STOPPED: the plan's window is at seven_day 94% ... at or over --plan-stop 70%; no arm started". The guard was not
raised or bypassed; the loop was stopped. Paid: $0. No row was added to usage.txt.

## Proposed change, for Max (no preset was changed)

Give lean-long the Skeleton output style (add skills.skeleton, drop `outputStyle: Concise`), only after the run in
piece 1 shows it. The expected saving is the turn 1-2 gap, about $0.09 a run on this sheet, not more: lean-bone and
lean-skeleton already show the floor of this family at $0.72 (-31% against bare), far from the goal's 50%.

## The single weakest point

Everything above is read from 5 runs an arm on one task, one model, one day, and no turn's ranges part. The style
lead rests on comparing presets that differ in six or more things at once; no run isolates the style.

## The next decider

When the plan window is under 70%: 3 runs of `lean-long~compact.indra` (about $2.50 at $0.81 a run) against today's
5 lean-long rows; then, if Max makes the preset, 5 runs of lean-long + skills.skeleton. Read both with
`splitGHM.py --gap`: the style is the carrier if turn 1's prompt at its end falls under 53k and the compaction leaves
turn 2.

## Not verified

- The ablation itself (refused by the plan stop; $0 spent).
- That the output style causes the extra tool calls: only a co-variation across presets.
- Why lean-long's first prompt is 3.2k tokens over lean-bone's, part by part: inferred from the init records (Task
  tool, two agents), not measured by `--startload` (it costs tokens).
- The 11-rows-a-run figure in the task text: the rows hold 10 a run.
- That a compaction inside turn 2 causes re-work: turn 2 tool counts go with it, the transcripts were not read for
  repeated reads.
- Ticket 43's two wrong answers were not read.
