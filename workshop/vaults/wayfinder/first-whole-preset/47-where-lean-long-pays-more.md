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
`cost_list_usd` (largest gap 0.0000), so the split adds up. Selftest: 18 checks; 15 planted mutations each fail it
(listed under "Second reader"), among them a drift forced to 0, the gap taken as a median, the run total without
turn 1, cache lifetimes priced as one, an unpriced model priced at zero.

    python -B workshop/bench/splitGHM.py --sheet "long-cloud-exam.toml e421333d6a2b" --model sonnet --repo f-proof --day 2026-12-04 --gap lean-long lean-bone
    python -B workshop/bench/splitGHM.py ... --arms lean-long,lean-skeleton --gap lean-long lean-skeleton
    python -B workshop/bench/splitGHM.py ... --arms lean-long,lean-short --gap lean-long lean-short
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

Start of session: `benchGHM.py --startgate` gives the presets' own files: lean-long 1,514 bytes (5 of 7 runs on
2026-12-05; the other 2 gave 1,139, the number first written here), lean-bone 1,515, lean-skeleton 1,497, lean-short
1,515 (all hook output). So lean-long's own files are the size of the others'; the varying 375 bytes are one of its
SessionStart hooks, not found here. The real first request (transcripts) is lean-long 20,302
tokens, lean-skeleton 19,811, lean-bone 17,116, bare 36,069. lean-long's +3.2k start over lean-bone is the Task tool
and two agent entries (apex-reader, apex-worker); priced over ~50 requests a run it is under $0.02 of cache read.

Pieces (loadout/presets/use/*.json):
- lean-long has, lean-bone lacks: compact.indra, subagents.base, subagents.lean, run.lean, tools.core with agents
  (bone: `--no-agents`), plugins.lean with five `--off`; settings `outputStyle: Concise`, `skillListingBudgetFraction`
  0.001 (bone 0.03); env CLAUDE_CODE_SUBAGENT_MODEL/EFFORT.
- lean-bone has, lean-long lacks: skills.skeleton (the Skeleton output style, `outputStyle: Skeleton`).
- lean-skeleton sits between: it has subagents.base and the Task tool like lean-long, and skills.skeleton like
  lean-bone, and costs what lean-bone costs ($0.720). So the Task tool and subagents.base are not where the $0.09 is.
- lean-short is lean-long with one setting changed: the same pieces, env and Concise style, `promptCacheTtl` 5m in
  place of 1h (`diff` of the two json files). lean-bone, lean-skeleton and lean-long all run at 1h.

lean-long minus lean-short (`--gap lean-long lean-short`; lean-short $0.696 a run [0.560-0.778], the cheapest lean arm,
below lean-bone's $0.718):

| turn | input | cache write | cache read | output | turn total | runs |
|---|---|---|---|---|---|---|
| 1 | -0.000 | +0.041 | -0.008 | +0.001 | +0.033 | overlap |
| 2 | +0.003 | +0.028 | +0.009 | +0.014 | +0.054 | overlap |
| 3-10 | -0.001 | +0.031 | +0.001 | -0.004 | +0.027 | 8 PARTS, rest overlap |
| run | +0.001 | +0.100 | +0.001 | +0.010 | **+0.113** | overlap |

In tokens (`--tokens`) lean-long writes 8.4k **fewer** cache tokens a run than lean-short (80.8k [68.2-88.8] against
89.2k [71.2-124.0]), yet pays $0.100 more for them: the whole gap is the write rate, 2.0x input for a 1h write against
1.25x for a 5m one (prices.json). Repriced at the 5m rate (same tokens, a reprice, not a run), lean-long's writes cost
$0.121 a run less [0.102-0.133], lean-bone's $0.106 [0.098-0.121], lean-skeleton's $0.108. So of the +$0.091 lean-long
over lean-bone, about $0.015 is the 1h rate on lean-long's extra writes; the other ~$0.076 is there at either rate.

## What is a result and what is a lead

- **Result (arithmetic on 5 v 5 rows):** the whole gap is in turns 1 and 2 (+$0.132); turns 3 to 10 give back
  about $0.04 (-0.042 from the rounded lines). By kind: cache write +$0.040, cache read +$0.031, output +$0.018, input +$0.002. No single turn parts
  (every turn overlaps), and the run totals overlap too (lean-long 0.677-0.908, lean-bone 0.688-0.757): ticket 43's
  difference is a difference of means, not a receipt.
- **Result:** lean-long ends turn 1 with a bigger prompt than lean-bone in every run (55.2-61.1k against 46.9-52.8k,
  ranges apart), so in 4 runs of 5 it crosses the 67k compaction line inside turn 2, the turn with the most work after
  turn 1. lean-bone never does (its compaction falls in turns 4-8).
- **Lead (1 and 2 runs on one side):** a run that compacts inside turn 2 costs more. Within each arm on its own
  (pooling them would mix two cache lifetimes about $0.11 a run apart): lean-long's 4 runs that compacted in turn 2
  cost 0.765-0.908, its one run that compacted in turn 4 cost 0.677; lean-short's 3 turn-2 runs cost 0.719-0.778, its
  2 runs that compacted in turn 4 or 5 cost 0.560-0.673. Turn 2 of a compacting lean-long run made 8-12 tool calls,
  the non-compacting one 4.
- **Lead, weak:** the faster growth in turn 1 goes with the output style, not with any piece lean-long holds alone. The
  two Concise arms make 22-32 tool calls and 9.3-12.1k output tokens in turn 1; the two Skeleton arms 21-25 and
  8.3-10.2k. skills.skeleton's own docstring measured the same direction on haiku (turns 3.6 -> 2.5). But lean-short
  has the Concise style, the same bigger turn-1 prompt (54.2-61.2k) and the same turn-2 compactions (3 of 5), and is
  still the cheapest lean arm: the growth costs most where every write is at the 1h rate.
- **Result (arithmetic on 5 v 5 rows):** lean-long minus lean-short, the one pair that differs in a single setting, is
  +$0.113 a run, of which +$0.100 is cache write, with 8.4k fewer write tokens: the cache lifetime is the largest
  effect this data isolates. The run totals still overlap (0.677-0.908 against 0.560-0.778).

## The 1 to 3 pieces most likely to carry it

1. **The 1h prompt cache (`promptCacheTtl` 1h), together with a compaction in turn 2.** Not a piece but a setting,
   and the largest effect isolated here: lean-short, which differs only in it, is $0.113 a run cheaper, $0.100 of it
   cache write. It does not by itself explain the gap to lean-bone (also 1h): repriced at 5m, lean-long still costs
   about $0.076 more. The likely link: an early compaction makes lean-long rewrite its prompt in turn 2, and at 1h each
   rewrite costs 2.0x input. Proof: already in the rows (lean-short); for the interaction, lean-short against a
   Skeleton arm at 5m, which does not exist as a preset: Max's call. ticket 25 and lean-short.json already record the
   other side: with a person pausing over five minutes, 5m cost 17% more.
2. **skills.skeleton, missing from lean-long** (Concise style in its place). Evidence: the family split above; the
   gap to lean-bone is in turns 1-2 where the work is; lean-skeleton (Task tool and subagents.base kept, Skeleton style)
   costs the same as lean-bone. Against it: lean-short has the same Concise style and is cheaper than both.
   Proof: lean-long with skills.skeleton added, 5 runs on this sheet against today's 5 lean-long rows. The bench's arms can only drop a piece (`preset~piece`), so this needs a preset (an experiment copy of
   lean-long plus skills.skeleton) or an add syntax in the bench: Max's call.
3. **compact.indra** (lean-long and lean-short; not in lean-bone). It is the one piece lean-bone lacks that runs
   code in these sessions (a PreCompact hook, once a run). Evidence against it carrying much: it cannot act in turn 1, where $0.048 of the gap is,
   and the summaries it shapes are no bigger; the compacting-turn premium is $0.105 for lean-long against $0.089 for
   lean-bone (about $0.016 a run, ranges overlap). Ticket 26 found it saves 19% on a task that compacts 5-9 times.
   Proof: 3 runs of `lean-long~compact.indra` against today's 5 lean-long rows. **Tried here and refused** (below).
- Fourth, lowest prior: **subagents.lean** (lean-long and lean-short): two agent entries in every request, and
   workflow step 3 names them. No helper was started in any of the 25 runs (subagents 0), so it can act only through start size, bounded under $0.02 a run
   with the Task tool's whole share. Proof: `lean-long~subagents.lean`, 3 runs.

## The ablation that was not run

`benchGHM.py --exam . --questions .../long-task/long-cloud-exam.toml --model sonnet --arm 'lean-long~compact.indra'`
was started once (keeper first: `KEEP OK (long-cloud-exam.toml: 0 faults)`). The bench refused it before any arm:
"STOPPED: the plan's window is at seven_day 94% ... at or over --plan-stop 70%; no arm started". The guard was not
raised or bypassed; the loop was stopped. Paid: $0. No row was added to usage.txt.

## Proposed change, for Max (no preset was changed)

Give lean-long the Skeleton output style (add skills.skeleton, drop `outputStyle: Concise`), only after the run in
piece 2 shows it. The expected saving is the turn 1-2 gap, about $0.09 a run on this sheet, not more. The cache
lifetime is not proposed for lean-long: it is the preset for sessions a person pauses, where 5m cost 17% more
(ticket 25). Separately, for runs nobody pauses, lean-short (the same pieces at 5m) already costs $0.696 here (-33% against bare's $1.046), the cheapest lean
arm; repricing says a Skeleton arm at 5m might reach about $0.61, a reprice and not a run. All far from the goal's 50%.

## The single weakest point

Everything above is read from 5 runs an arm on one task, one model, one day, and no turn's ranges part. The style
lead rests on comparing presets that differ in six or more things at once; no run isolates the style. The one clean
pair (lean-long against lean-short, cache lifetime only) points away from the style and toward the 1h write rate,
and that rate cannot be the whole gap to lean-bone, which also runs at 1h.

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

## Second reader

A skeptic reviewed the first commit (5af8cc5c) and reported four findings. Each was reproduced first.

1. **lean-short left out (wrong number).** Reproduced: `--gap lean-long lean-short` gives run +0.113, cache write
   +0.100, and -8.4k write tokens; the two json files differ only in `promptCacheTtl`. Fixed in the ticket: the
   lean-long against lean-short table and token note added; the "$0.72 floor" sentence removed; the 1h cache (with a
   turn-2 compaction) named as candidate 1; the pooled Concise lead split per arm; the style lead marked weak because
   lean-short has the same growth and is cheapest; the 1h rate's share of the gap to lean-bone (about $0.015) repriced.
2. **lean-long start bytes 1,139 (wrong number).** Partly reproduced: `--startgate` gave lean-long 1,514 in 5 of 7 runs
   on 2026-12-05 and 1,139 in 2 (one from the worktree, one from /tmp). Fixed: the line now says 1,514 and that 1,139
   also occurs; lean-long's own files are the size of the others'. Why one SessionStart hook prints 375 bytes less on
   some runs was not found (benchGHM.py is not this ticket's to change).
3. **The selftest could not fail on drift (weak test).** Reproduced with a scratch mutation (`drift = max(drift, 0.0)`
   passed the old selftest). Fixed: one planted row has `cost_list_usd` off by 0.01 and drift must read 0.01.
4. **Six more planted bugs survived (weak test).** The skeptic's script was gone from the scratchpad, so a new one
   applied 15 mutations in a scratch copy (x22GHM and budget.bill linked). Fixed in the selftest: turn-2 outputs
   5000/5000/6800 (mean is not median); a small overlapping gap in turn 1, so the run total must hold every turn; the
   gap taken B minus A must read PARTS (cheaper); a tie must not part; a run missing a turn counts 0; rows with
   helpers and with two models must be refused; a row with no phase must stay out. Now 15 of 15 mutations fail it:
   drift forced to 0, gap by median, cheaper branch gone, missing turn skipped, helpers not refused, two models not
   refused, run total without turn 1, no-phase rows kept, day filter gone, repo filter gone, compaction flag lost,
   input priced twice, PARTS with >=, cache lifetimes priced as one, unpriced model priced at zero. The tool's output
   on the 250 rows is unchanged (no code outside the selftest and docstring changed).
