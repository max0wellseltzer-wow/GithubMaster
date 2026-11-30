---
type: result (the skeptic ticket: refute the headlines of 22-cards and 22-the-x-stacks; which presets' pieces carry the savings)
status: measured 2026-11-28. Item 1: 22-cards' headline and the x-apex number checked; the lean stack run as a throwaway coding task (6 runs) and on the headroom exam (3 sittings). Item 2: free, done.
files: `28-the-skeptic.md` only. Scratch (not committed): the throwaway repo, the probes and the sittings, under the session scratchpad. Scripts used: `22-cards/tally.py`, plus one-off readers of `22-cards/*.tsv` and `workshop/bench/usage.txt`
---

# 28-the-skeptic: refuting the headlines, and which pieces carry the savings

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

## Verdicts on the headlines

| Headline (ticket) | Verdict | Numbers |
|---|---|---|
| lean stack -72%, 35/35 right, haiku, 7 lookups (22-cards "Headline") | **STANDS ONLY FOR** 7 haiku lookups, one session, no edits, no headroom | round2.tsv, 5 v 5: bare median $0.00456, lean $0.00127 = -72.1%; every lean run ($0.00089-0.00135) under every bare run ($0.00423-0.00655): RECEIPT. Long 7-turn session (long2.tsv): bare $0.01610, lean $0.00445 = -72%, every lean run under every bare run: RECEIPT |
| wild stack -81%, 35/35 right (22-cards "Headline") | **STANDS ONLY FOR** the same 7 lookups | round2.tsv: $0.00088 vs $0.00456 = -80.7%; RECEIPT holds (max wild $0.00113 < min bare $0.00423). Its lever replaces the system prompt, so it also changes what the model is told; that is not separated from the cut |
| "answers still right" on the lookups (35/35 both) | **NOT SHOWN** (no headroom to test it) | bare was never wrong on these lookups: 35/35 (round2), 7/7 x 3 (screen.tsv), 35/35 (long2). A stack cannot lose right answers that bare never loses |
| x-apex -65%, 4 runs, paired TIE (22-the-x-stacks) | **STANDS** on cost, wide sonnet, 4 runs; quality still TIE | usage.txt, sheet `wide-exam.toml c8fc1f123a30`: bare median $0.467 (10 runs, 7 right), x-apex $0.154 (4 runs, 4 right) = -67%; every bare run ($0.417-0.571) dearer than every x-apex run ($0.142-0.217): RECEIPT. Fisher exact 4/4 v 7/10: p = 0.5 |
| x-apex "not proven safe: 1 WRONG run" (22-the-x-stacks, round 4) | **FALLS** as stated: the usage rows say more | `long-cloud-exam.toml 338c0599881e`, sonnet: x-apex 20 right of 30 rows, bare 30 of 30. Fisher exact p = 0.0008. Median cost x-apex $0.017 v bare $0.030 (-43%). The round-4 "2/3 right, $0.40" figure for the long task cannot be matched to these rows (see "data conflicts") |
| "rtk costs money on this task" (22-the-x-stacks, item 4) | **FALLS** on the rows that test it | c8fc sonnet wide: arms holding rtk.base have median $0.286, arms without $0.349 (23 v 28 arms). a0e0 sonnet wide: the class compact.base + rtk.base is cheaper (-30%) |

## Item 1 in detail

### The meter (free, no run)
- **Recomputed from raw tokens.** Each round2.tsv row was priced from its own input, output, cache-read and cache-write
  tokens at haiku 5.5's under-100k rates in `loadout/kits/limit/budget/budget.bill/prices.json` (read 0.01, write 1h 0.20,
  input 0.10, output 0.50 per million). Every row matches its `total_cost_usd` within 4.5e-6 (the column is rounded to 5
  decimals). The medians in the headlines reproduce: bare 0.00456, lean 0.00127 (-72.1%), wild 0.00088 (-80.7%).
- **Same sheet, model, machine, day.** round2.tsv has no sheet, machine or day column. Its five runs per arm were written
  by one `arms.py` call, interleaved by run number. That is the likely same batch; the rows do not prove it.
- **Equal runs.** 5 v 5 for every arm in round2; 5 v 5 for the long session.
- **RECEIPT rule** (`benchGHM.py --rent` reading: every run without costs more than every run with). Holds for lean (max
  $0.00135 < min bare $0.00423), wild (max $0.00113), `sys+mintools+lean`, `bashonly+lean+low+nothink`, and
  `sys+bashonly+...+noskills`. Fails for `sys` alone (+21%, the replaced system prompt costs more on its own; ticket 22
  already says so).
- **Meter disagreement (not a refutation, a hole).** `bill.py` says Haiku 5.5 takes a higher tier when a request's
  prompt is over 100,000 tokens (input + cache read + cache write). Bare's round2 runs held 87,993 to 183,637 prompt tokens
  in total; the lean runs 16,696 to 26,083. Priced with the higher tier for bare, the bare median would be about $0.0228
  (5x the claude total). claude's own total priced bare at the low tier. That is an upper bound (the tier is per request and
  the rows hold run totals), but it means the bench's `list $` and `bill.py` disagree on the same tokens. Either way the
  direction holds; the size of -72% and -81% depends on which price is right.
- **Units.** `cost_list_usd` comes from two sources: `usage_from` = `modelUsage` on 3,058 rows, `usage` on 380 rows.
- **Grader.** `arms.py` grades an answer by `endswith(truth)`, so `145` passes for a truth of `45`. The TSVs keep counts,
  not answers, so the 35/35 cannot be re-graded from the rows.

### The task (free)
- The seven lookups: bare is right on every run (35/35 round2, 35/35 long2, 3 of 3 screen.tsv runs at 7/7). There is no
  headroom, so "answers still right" was never tested against bare. The ticket's "the saving is not the grade" is
  therefore an absence of evidence, not a result.
- Headroom does exist elsewhere. `headroom-task/headroom-exam.toml` (haiku, bare): 36 of 60 right (sitting `d0d6`), 12 of 24
  (sitting `d4e9`). No lean-stack arm has been run on it; see the sittings below.
- The lookups are not "a long multi-session project". round2 is one `claude -p` session per run. The long task is one
  session of seven `--resume` turns, each after a forced `cat` of a big file. Nothing in it is multi-session.

### The mechanism (three one-word sessions, then four per arm, about $0.01 in all)
- Init event (`stream-json --verbose`, one `ok` prompt): bare 41 tools and 50 skills listed; lean 4 tools (Bash, Glob, Grep,
  Read) and 0 skills; wild the same as lean. So the tool and skills levers reach the request in this claude (2.1.332).
- Thinking. The stack's `no thinking` lever (`CLAUDE_CODE_DISABLE_THINKING=1`) was **not** reproduced. Thinking tokens on
  the same tool prompt, four runs each: lean `[0, 0, 417, 0]`; bare `[273, 132, 0, 145]`; bare with the variable set
  `[145, 184, 205, 130]`. The variable did not visibly remove thinking. Ticket 22 says a logging proxy saw "no thinking block":
  not reproduced here (n = 4 per arm; a lead). In usage.txt the ten rows with the flag have a median of 23.5 thinking tokens
  against 65 for 1,254 other preset rows: weak support only.
- Effort low: not checked in this session (the stream does not show it).

### What the stack breaks (throwaway repo, one small coding task)
The task (`textkit`, in the session scratchpad, not in the repo): three functions, two bugs (`slugify` does not collapse
or strip separators; `wrap` allows lines one character too wide). Three visible unittest tests fail before, all pass after.
A hidden file of five more checks fails three of five before and is run after. Tests are compared by hash
before and after: unchanged in all six runs.

| Question | Bare (3 runs) | Lean stack, as shipped (3 runs) |
|---|---|---|
| Tools in the request | 41 + 50 skills | 4 (Bash, Glob, Grep, Read), 0 skills |
| Can it write a file? (probe: "create probe.txt with hello") | yes, Write tool | **yes, through Bash** (`cat`/redirect); the Write tool is gone, not the ability |
| Plan mode? (probe: "enter plan mode") | no EnterPlanMode tool in its list: NO_PLAN_TOOL | NO_PLAN_TOOL. Plan mode is not lost by this stack, it was never in the headless list. Interactive plan mode and `--permission-mode plan` untested |
| Can it run tests? | yes (Bash) | yes (Bash, `python3 -m unittest`) |
| Edits in the coding task | Bash + Edit (2 Edit calls each run) | Bash only (python or sed) |
| Visible and hidden tests after | 3 of 3 pass both | 3 of 3 pass both |
| Test files changed? | no (3 of 3) | no (3 of 3) |
| Cost, median (range) | $0.00515 (0.00495-0.00572), 5 to 7 turns | $0.00156 (0.00155-0.00159), 4 turns |
| Saving | | **-70%**; every lean run under every bare run: RECEIPT on this task |

What the stack takes away, from the init lists: WebSearch and WebFetch, ToolSearch (so deferred tools can never be
loaded), the Skill tool and every skill, Task (no helpers), ListConnectors and SearchMcpRegistry (no MCP
discovery), NotebookEdit, Monitor. Write and Edit are denied by name; Bash does the same work. The deny list is a list of
names, not a capability cut.

Quality on this task: no difference, because bare passed all three too. The task is too easy (bare costs $0.005) to
separate quality. The headroom sittings below are the test that can.

## Item 2: which pieces carry the savings (free, no run)

**Scope.** usage.txt: 3,457 rows, 225 arm names, 111 of them preset names (`loadout/presets/use/` and `experiments/`). One
row is one run (each sheet has one `q`). Nine sheet+model groups have at least 8 distinct arms. Four of them have at least 8
preset arms and are analysed below. The other five have none: the haiku `x-stacks long-cloud-exam.toml` group (49 arms,
1,160 rows) is made of `x+<piece>` and `x-<variant>` names, which are not presets; its right-rates run from 0.00 to 1.00 on
arms with 10 to 50 rows each, so its grade is not a stable quality signal either.

| Group (sheet, model) | Preset arms / distinct arms tried | Runs | Right, all rows |
|---|---|---|---|
| wide-exam c8fc, sonnet | 51 / 60 | 131 | 47 arms at 1.00; `ultra-cloud` 0.00, `lean-long` 0.67, `x-cross-diet-brace-sutra` 0.67, `heir-all-short` 0.80 |
| long-cloud 338, sonnet | 46 / 47 | 850 | 38 of 46 arms below 1.00, down to 0.00 (`t20-force-sutra`, `t20-list-sutra`, ...); bare 30 of 30; see x-apex above |
| long-cloud 7f09, sonnet | 12 / 12 | 160 | 1.00 for every arm |
| wide a0e0, sonnet | 17 / 22 | 25 | 1.00 |

"Every genome ever tried is counted": the counts above include every distinct arm name on each sheet, presets or not. Across
the file the count is 225 names; the 114 that are not presets are not in the piece table, but they are tried arms.

**Method.** A piece is the first word of each entry in a preset's `pieces` list. For each group: each arm's median
`cost_list_usd`; for each piece, the median of the arm medians of the arms holding it against those that do not; the
arm right-rate on each side; and whether every holder run is dearer than every non-holder run.

### The pieces, grouped by the arms that hold them together

A set of pieces that is held by exactly the same arms is one lever for this data. Wide c8fc (51 preset arms):

| Pieces (identical holder sets) | Holders / not | Median arm $ holder vs not | Cheapest holder |
|---|---|---|---|
| tools.lean | 43 / 8 | 0.307 vs 0.453 (-32%) | x-apex $0.154 |
| cache.keep | 34 / 17 | 0.285 vs 0.429 (-34%) | x-apex |
| fractal.base | 33 / 18 | 0.272 vs 0.403 (-33%) | x-apex |
| packet.state, subagents.base | 33 / 18 | 0.283 vs 0.412 (-31%) | x-apex |
| compact.base | 31 / 20 | 0.271 vs 0.412 (-34%) | x-apex |
| deny.base | 31 / 20 | 0.271 vs 0.401 (-32%) | x-apex |
| fractal.rules, graphify.base | 31 / 20 | 0.271 vs 0.403 (-33%) | x-apex |
| trim.pointer | 38 / 13 | 0.296 vs 0.437 (-32%) | x-apex |
| plugins.lean | 35 / 16 | 0.283 vs 0.412 (-31%) | x-apex |
| rtk.base | 23 / 28 | 0.286 vs 0.349 (**-18%, holders cheaper**) | x-grep $0.210 |
| compact.indra | 2 / 49 | 0.519 vs 0.321 (+62%) | lean-long |
| skills.lang | 8 / 43 | +2% | heir-all-short |
| fractal.herdr, memory.recipes | 6 / 45 | -4% | heir-all-short |
| reads.fence, reads.once, reads.outline | 4 / 47 | -4% | heir-all-short |
| deny.tools; graphify.base+map; packet.delta, packet.receipts, tools.unused, trim.diff, trim.quiet, trim.shell | 1 / 50 each | +23%; +132%; +124% | single arms |

The other three groups show the same pattern. long-cloud 338 (sonnet): `plugins.on` 43/3 +36%, `subagents.base` 45/1
+36%, `rtk.base` 45/1 +56% (single-arm contrasts, not usable). a0e0 (sonnet): the class `compact.base` + `rtk.base` (5 holders)
-30%; `tools.lean` 9/8 -25%; `trim.pointer` 10/7 -24%. long-cloud 7f09: `subagents.base` 11/1 -44%, `compact.base` 10/2 -30%.

**Why this is not a receipt.**
1. Pieces travel together. In every group the large contrasts are whole classes that appear and disappear as one. There are
   no arms that differ by one piece in the set, so no within-group contrast isolates a piece.
2. The non-holders are other arms. A "not" arm differs from a "holder" arm by many pieces, and by env, settings and effort,
   so the median gap is the gap between two families (race-*, t20-*, x-*), not a piece.
3. The arms were chosen after their results: x-apex, race-short and lean-long were built from earlier winners. The cheapest
   third is selected on cost, so its contrast is biased toward cheap (winner's curse).
4. Right-rates are 1.00 for most arms in three groups. The 38 arms below 1.00 on the long task make that sheet a poor
   quality test for pieces: its grade is bimodal. The only piece-level quality signal is `compact.indra` (2 arms, 0.33 right)
   and `compact.window` (2 arms, 0.30 on the long task), and both have two arms.
5. Many arms have 1 to 4 runs. A class median over 2 to 4 arms is a lead, at most.
6. No class passes the RECEIPT rule on the existing rows: for every class, the most expensive holder run is above the
   cheapest non-holder run. The check was run for all 53 classes that have a contrast (16, 20, 8 and 9 in the four groups).

### Carried or carrying

"Carried" = present in at least half of both the cheapest and the dearest third of arms (cost order within the group).
"Carrying" = present in most of the cheapest third and rare in the dearest.

- wide c8fc (17 arms per third): carried by the 50% rule: `tools.lean`, `trim.pointer`. Carrying candidates: `fractal.base`
  (100% of the cheapest third, 29% of the dearest), `tools.lean` (100% v 53%), `plugins.lean` (100% v 41%), `cache.keep` (94% v 35%),
  and `compact.base`, `deny.base`, `fractal.rules`, `graphify.base`, `packet.state`, `subagents.base` (94% v 24 to 29%).
- long-cloud 338 (15 per third): carried, present in both thirds: `cache.keep`, `compact.base`, `deny.base`, `fractal.base`,
  `fractal.rules`, `graphify.base`, `packet.state`, `plugins.lean`, `plugins.on`, `rtk.base`, `subagents.base`, `tools.lean`,
  `trim.pointer`. No piece is carrying there.
- a0e0 (5 per third): `tools.lean` 100% v 0%, `trim.pointer` 100% v 20%, `rtk.base`, `plugins.lean`, `deny.base`, `compact.base`,
  `cache.keep` 60% v 0%. Five arms a side is nothing.
- long-cloud 7f09 (4 per third): `compact.base` 100% v 50%; the rest carried.

So the pieces that appear in cheap and dear arms alike are the carried ones: the whole `x-apex`-style bundle, the `fractal`
and `graphify` pair, `deny`, `packet.state`, `subagents.base`, `plugins.lean`, `trim.pointer`. None of this separates them.

### The rtk claim does not survive the rows

22-the-x-stacks, item 4, says "rtk costs money on this task again. Every arm that drops rtk.base is cheaper". On the
wide c8fc sonnet rows, arms holding `rtk.base` are the cheaper group (median $0.286 against $0.349 for 28 arms without it,
23 v 28 arms). On a0e0 the class `compact.base` + `rtk.base` is 30% cheaper. The ticket 17 race-rtk result (+59%) is a
different comparison (`race-rtk` against `race-short`, one run each side). The claim should read: unsettled.

### Leave-one-out tests, cheapest first

No class has a receipt on existing rows, so each needs a run. The cost of a leave-one-out (LOO) is 3 runs of the arm with the
class removed; the host's own median per run is the estimate (its runs are already in the file).

| Rank | LOO (host minus class) | Sheet | Host cost per run (rows here) | 3 LOO runs | Apparent effect to test | Note |
|---|---|---|---|---|---|---|
| 1 | x-apex minus `cache.keep` | wide c8fc, sonnet | $0.154 (4) | ~$0.46 | -34% | one run of race-short minus cache.keep exists (22-the-x-stacks item 5: $0.390 v $0.273): a lead, not a receipt |
| 2 | x-apex minus `fractal.base` (or `fractal.rules`+`graphify.base`) | wide c8fc | $0.154 | ~$0.46 | -33% | no prior receipt; cheapest unrecorded piece of the bundle |
| 3 | x-apex minus `packet.state` (or `subagents.base`) | wide c8fc | $0.154 | ~$0.46 | -31% | no prior receipt |
| 4 | x-apex minus `plugins.lean` | wide c8fc | $0.154 | ~$0.46 | -31% | 35 holders |
| 5 | race-short minus `compact.base` + `rtk.base` | wide a0e0, sonnet | $0.288 (1) | ~$0.86 | -30% | the rtk sign conflicts with item 4 of 22-the-x-stacks: test this one first |
| 6 | x-grep minus `rtk.base` | wide c8fc | $0.210 (3) | ~$0.63 | -18%, holders cheaper | sign opposite to the ticket's claim |
| 7 | x22-effort-low minus `subagents.base` | long-cloud 7f09 | $0.020 (10) | ~$0.06 | -44% | cheap, but this is the long task: x-apex-style long-task arms lost right answers (see above); the cost units here do not match ticket 22 (see data conflicts) |

Lead, not result: on the long task x-apex is 20 of 30 right against bare 30 of 30 (Fisher p 0.0008). Any LOO on a long-task
host should run with a right-count, not only a cost, and at least 5 v 5.

### Data conflicts found while doing this

- long-cloud 338, sonnet, `x-apex`: 30 rows, median $0.017 (mean $0.04), 20 right. Ticket 22-the-x-stacks round 4 gives the long
  task's x-apex as "2/3 right, 0.40 a run". Both cannot be the same sheet's rows; the usage file is the one this ticket reads.
- The bench's `bare` arm on the 7 lookups runs with `--allowedTools Bash,Read,Grep,Glob` in `arms.py`, so bare could not
  Edit or Write there. It does not matter for lookups, but it means "bare" in the bench is not the default bare on other tasks.

### The headroom exam, lean stack (the one task with headroom; three sittings, haiku, about $0.21 in all)

`headroom-task/headroom-exam.toml`: one session, six changes to `loadout/usageGHM.py`, one per turn, graded by six hidden
parts run after the session. Run here as a copy of `loadout/` and `README.md` with `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000`
(the sheet's own env), the lean arm's flags and settings, and `--resume` between the six asks. Not the bench's `--exam`
runner, so it is not the same machinery. Bare figures are the bench's own haiku sittings on the same sheet (usage.txt,
`d0d6ea331103`, 10 sittings, 6 RIGHT; parts passed 2, 6, 3, 1, 6, 6, 6, 3, 6, 6).

| Arm (haiku, headroom exam) | Sittings | RIGHT (6 of 6) | Parts passed, each sitting | Cost per sitting |
|---|---|---|---|---|
| bare (bench, 27 Nov) | 10 | 6 | 2, 6, 3, 1, 6, 6, 6, 3, 6, 6 | $0.24 to $0.39 (README) |
| lean stack (this ticket, 28 Nov) | 3 | 2 | 6, 6, 2 (parts 1, 2, 5, 6 failed in the third) | $0.074, $0.070, $0.065 |

The lean stack's three sittings score like bare's ten (mean 4.7 against 4.5 parts). Cost is about a quarter of bare's
(the lean cost is list $ from claude's own total, the same meter as the bench). Three sittings is a lead: the ranges
overlap completely and nothing here separates them. In the third sitting parts 1, 2, 5 and 6 failed. The README says parts 1, 2 and 5
all read `--cold`, and that bare's failures were of the same kind (a later change breaking `--cold`). I did not read the diff.

## Headline verdicts, final

- **lean -72%**: STANDS ONLY FOR the seven haiku lookups (one session, no edits). Its quality on those is not measured
  (bare never wrong there). It is also the stack that cannot Write or Edit by name, and its one edit-task run passed.
- **wild -81%**: STANDS ONLY FOR the same lookups, and the replaced system prompt is part of the saving (so it is an
  instruction change, not only a cut).
- **x-apex -65%** (wide, sonnet, 4 runs): STANDS on cost, RECEIPT on those rows; quality TIE on those rows (4/4 v 7/10, p 0.5).
- **x-apex "1 WRONG in 4" on the long task**: FALLS as stated; the rows show 10 of 30 WRONG (20 right against bare's 30 of 30,
  p 0.0008). x-apex is a cost cut that loses right answers on the long task at sonnet. Treat the -65% as cost on the wide task
  only.
- **lean stack on a task with headroom** (new): NOT FALSIFIED on 3 sittings: 2 of 3 RIGHT; bare 6 of 10. Lead only.

## What is a result and what is a lead

- Result (receipt, the bench's rule, 5 v 5 or more): lean -72% and wild -81% on the seven haiku lookups (round2, long2);
  x-apex -67% on the wide sonnet task (4 runs, every bare run dearer than every x-apex run, bare 7 of 10 right).
  Lean -70% on the coding task (3 v 3, all right on both; a result for that task only and too easy to show quality).
- Result (counts, not a claim): the four groups of piece classes in item 2 (53 classes); no class is a receipt on existing rows.
- Lead: lean on the headroom exam (2 of 3 right); the thinking-token probes (the no-thinking lever not reproduced, n=4);
  the rtk sign flip; every carrying candidate.
- Not measured: interactive sessions (plan mode, typed slash commands), any task longer than one session, any second model.

## The single weakest point

The task set. Every receipt in this ticket is on a task where bare is never wrong (the lookups) or where bare passes
everything (the coding task). The only task with bare headroom is the headroom exam, and the lean stack has three
sittings on it. Second: the meter. `bill.py`'s tier rule (prompts over 100,000 tokens priced higher) and the claude total
the bench uses disagree about bare's price by about 5x, so the size of the headline saving depends on which one is the bill.

## Next decider

1. Run lean and bare 5 v 5 on the headroom exam, same day, through `benchGHM.py --exam` (a preset for the lean stack is
   needed; the arm is not a bench preset). Pass if lean holds 4 or more of 5 RIGHT and bare stays near 6 of 10; fail if lean
   falls under 3 of 5.
2. Settle the meter: read one real bill (or Anthropic's own usage page) for a day with a haiku request over 100,000 tokens,
   and compare it with `bill.py` and with `total_cost_usd` for the same session.
3. Then the leave-one-out tests in item 2, cheapest first: x-apex minus `fractal.base`, `packet.state`, `plugins.lean`,
   `cache.keep` (wide, sonnet, about $0.46 each at 3 runs), and race-short minus `compact.base` + `rtk.base` (about $0.86) to test the rtk sign.

## Spend and what was not verified

- Paid, haiku only: about $0.30 in all (throwaway coding task 6 runs, $0.017; write and plan probes, $0.007; stream-json
  init probes and thinking probes, about $0.02; headroom sittings, $0.21). Cap $8.
- Not verified: the bench's own runner on the headroom exam (I used a copy-and-resume runner); interactive plan mode;
  a logging proxy for the request body (the init event was used instead); effort low; any sonnet run.
- Data conflicts, not resolved: long-cloud 338 x-apex (usage.txt: median $0.017, 20 of 30 right) against ticket 22-the-x-stacks
  round 4 (2/3 right, $0.40). The haiku `x-stacks` long-cloud rows (1,160) have right-rates from 0.00 to 1.00 across arms.
- `benchGHM.py` was not edited; `--map` was not run; nothing was pushed.

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: wide-exam c8fc, sonnet: 51 preset arms of 60 distinct, 131 runs
  Later reading: Replace with the counts that reproduce on the stated cut, e.g. 'rows before 2026-11-28: 134 runs, 63 distinct arms', and drop the preset split unless its method is written down.
- Claim: rtk.base holders on wide c8fc sonnet: median $0.286 (23 holders) vs $0.349 (28 non-holders), holders -18%
  Later reading: 'rtk.base holders (rows before 2026-11-28): median $0.286 over 23 arms vs $0.349 over 31 arms, -18%' (or state the arm-matching method that gives 28).
- Claim: long-cloud 338 x-apex median $0.017 v bare $0.030 (-43%)
  Later reading: Change '-43%' to '-45%' (or give the medians as $0.0166 v $0.0301, -45%).

