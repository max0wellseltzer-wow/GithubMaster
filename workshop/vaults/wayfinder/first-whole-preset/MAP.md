# Map: the first whole preset

## Destination

The spec of one whole workflow preset for long, context-heavy projects. It uses Graphify, Obsidian, RTK and
the other tools together. The usage it saves, net of its own cost, is measured on the same tasks under other
settings, by more than one measure.

## Notes

- Skills every session on this map consults: grilling and domain-modeling for a grilling ticket, research for
  a research ticket, prototype for a prototype ticket.
- How to repeat this way of working in another repo or session, and what a handoff does not carry: REPEAT.md.
- Master already has whole presets: `loadout/presets/*.json`, applied by `presetGHM.py`. This map builds on
  them, it does not make a second kind.
- Settled with Max while charting, 2026-11-22:
  - GithubMaster is (a) a library of pieces that set up a workspace, (b) a lab where a real mistake becomes a
    guard proven in a live session, and (c) the one source of guards, files, folders, protocols and user
    rules from which anyone builds and keeps a custom or semi-custom workflow, and the console for every
    project as far as Claude sessions go.
  - No finish line. Each map has one; when it is finished it goes into the downloadable GithubMaster.
  - What is measured is Claude usage in general, not tokens alone, by many measures; token counts from the
    console and agents are one of them.
  - Proof: measured numbers, Max's judgment, and code output together. A session's report of its own work is
    a lead to check.
  - The first preset is the slower, cheaper one. Max, 2026-11-23: "longer and cheaper is for sure the first build
    I want to make with you. Its the one I will use the most." Wall time may grow; usage may not. A stackable on
    top is "allowed unless it changes what the preset fixes", so one that buys speed with usage is refused.
  - The tool cut: lean-long keeps tools.lean. Max, 2026-11-23: "Keep tools.lean". Later the same day: "I want to
    create multiple presets, stacks, and maps for usage saving workflows. So have one that still runs deny.tools."
    So deny.tools stays a stackable too, and solo-recall runs it.
  - No cap on what finding the best combination may spend. What fails is a measure that costs more usage
    than it saves over a long project, and that cost is always counted.
  - Max, 2026-11-23, answering the grilling: "factor you opinion and judgment as a factor whether it can be
    proven or not" (what counts toward 99%); a plugin is switched off only after making "sure there truly is not"
    a saving; connectors and anything else that "does the work of claude" are to be "Automatically or semi
    Automatically installed for instant use" by a stack; the preset records "every possible claude setting AND
    claude implement AND more"; Max's languages become stackables used by presets; build order: "what ever
    order will allow you to get the most work done. BUILD EVERYTHING".

## Decisions so far

- [What is measured already](02-what-is-measured-already.md): no preset has a measured number; one haiku task shows fractal cards cutting input tokens by 43% (mean of two runs each).
- [What a stackable is](04-what-a-stackable-is.md): anything a stack can name; a preset always wins; stackables go on top unless they change what it fixes.
- [The task set](03-the-task-set.md): recall, build, a long task that compacts, and resuming it after /clear; each checked by code.
- [Usage measures](01-usage-measures.md): one `-p` JSON run and the transcripts give tokens, cost, time and compactions. Plan use has five ways to be read, each in its own unit; the status line is not one of them for a headless run (it never runs in `-p`: seen live 2026-11-24, CLI 2.1.331), and `~/.claude/statusline.py` keeps no log of it (findings page, 2026-11-28).
- [Tools not used yet](05-tools-not-used-yet.md): measure Token Optimizer first, then Codex, pyright-lsp and ast-grep; none has a measured saving.
- [Measuring harness](06-measuring-harness.md): `benchGHM.py --exam --arm`; on short recall, solo-recall cost more than no preset (35% more cache read, 2.4x the time), one run each. On the long task, which compacted three times in both arms, both passed and solo-recall cost 23% less
  at list price but took 1.8x as long, and its fractal-out/ folder fails Autotrade.3's filing check.
- [Where the cost goes](10-where-the-cost-goes.md): on Max's real transcripts, 10.4% of all cost (25.5% of the last 14 days) was conversations left an hour and written again, with compaction switched off in his settings; `compact.window` turns it on with a window of 300,000, seen live to fire at 271,080.
- [Skills on long sessions](20-skills-on-long-sessions.md): no skill or plugin beat lean-long on the long task; lean-long 24% under bare; caveman and context7 switched off in it.
- [Cross-bred stacks across a /clear](21-syn.md): on sonnet no cross beats lean-long; lean-long 44% under bare.
- [Caveman by hook](22-caveman-by-hook.md): the plugin wins only on long talks (lean-talk); ties on build work.
- [TOLL and REPAY](25-toll-and-repay.md): 77 arms on the long task; only the 5-minute cache wins, on runs nobody pauses (lean-short, -27%); not for cloud sessions with a person in them (+17%).
- [What the prefix costs](15-what-the-prefix-costs.md) (closed): five runs an arm on the long task; a 5-minute cache is cheaper with no person in the run (lean-long median $0.160 against $0.213), the 1-hour default is right for Max's interactive sessions; on resume after /clear lean-long is 36% cheaper than bare over both sessions (measured 2026-11-23, sonnet).
- lean-long's receipt: `benchGHM.py --rent` (run 2026-11-28) gives the whole of lean-long against bare a RECEIPT on the long task with a 5-minute cache (momentum, 3/3 runs, +$0.144 a run), on the momentum rows from before the pieces hash was kept (6/6, +$0.160), on task 4's session 1 (4/5, +$0.197), and packet.state one on task 4's session 2 (4/4, +$0.077). No other single piece has one. lean-long also has RECEIPT rows on long-cloud phases 1-3 (4/3 runs), on wide-four (sonnet, 3/10 and 5/10) and on wide-resume (haiku, 3/3); a RECEIPT is cost only: on wide-four 7291633797a3 lean-long was right 0/3 against bare's 7/10, and every wide-resume run in both arms was wrong (re-run 2026-11-28 by the DOCS verify). Receipts are list price, not plan usage.
- [What a compaction costs](23-what-a-compaction-costs.md): a compaction is a request and costs usage (seen live); idle compaction needs a 1-hour cache and is skipped near the plan's limit; the threshold is min(window - 33,000, (window - 20,000) x override): 257,600 at 300,000 with this host's 92, 267,000 with no override, 67,000 at 100,000 (six runs, seen live 2026-11-28, CLI 2.1.332). After a 400 s gap on a 5-minute cache at about 100,000 tokens, `/compact` sent 71,329-72,031 tokens as plain input; a return after a handoff note wrote about 8,450 (3 seeds, haiku: a range; ghm/run-idle usage.txt lines 3458-3577).
- Wave 3 runs, 2026-11-28, haiku, CLI 2.1.332, list price, plan usage not read (rows carry plan_void "null meter"); not merged on this date, rows on the branches named:
  - E1, about 38,000 tokens, 2 seeds (a lead): recall handoff 15 and 15, compact 15 and 14, no note 5 and 5 of 15; cost per run handoff $0.0093, compact $0.0069-0.0070, no note $0.0060-0.0069 (ghm/run-e1, usage.txt lines 3458-3475, page 21-e1.md there).
  - E1 follow-up, seed 1, one run per arm (a lead): leaving any one of the handoff note's 15 sections out still recalled 15/15; leaving out the By code block recalled 14/15; `/compact` with one sentence of instructions recalled 15/15 at $0.0072 against the whole note's $0.0185 (ghm/run-e1b, usage.txt lines 3458-3538, page 21-e1b.md there).
  - Tool-result clearing at a cold return, 3 rounds (a range): the return's prompt came to about 44,800 tokens against about 60,030 staying (25% less), recall 18/18 both, the cleared results got back by re-running 1-2 commands; the handoff arm recalled 15/18 (ghm/run-clear, usage.txt lines 3458-3483, exp 20261128-150644-s0). CLAUDE_CODE_EXTRA_BODY is undocumented; nothing ships.
  - trim.pointer on its new code, 3 rounds (a range): no difference (see [where the cost goes](10-where-the-cost-goes.md)).
  - Mechanism proofs, one run each (leads): cache.handoff's hold, finish, wake and cold-timer rules, PreCompact holds before an automatic compaction, the doctor's clash with no override, the reader naming lean-reader (ghm/run-proofs, commit 7f341bd; rigs in the session scratchpad, run-proofs/).
- Proposed, not a rule until Max says (2026-11-28): one run is a lead, three runs a range, six or more paired rounds a measure; a page says which of the three it has.
- [For Max](FOR-MAX.md): every decision the 2026-11-24 build plan leaves to him, the prepared settings diff and the 0.03 table.
- [Every saver saved](23-every-saver-saved.md): every technique from the handoffs and tickets 01-22 in one table, by verdict, with its install command; 34 pieces no command installed are in five new stacks (rhythm, meters, quality, memory-lab, toolbox).
- [24-lead-helpers-measured](24-lead-helpers-measured.md): lead-helpers does not pay as shipped (-1% vs bare, 0 helpers in 6 runs): moved to experiments/helpers/; several folders -> lean-long (-29%)
- [REPAY under compaction](26-repay-under-compaction.md): a task that compacts 5-9 times; compact.indra saves 19%; the read ledger costs (its recall feeds the next compaction).
- [17 the contest](17-the-contest.md) (resulted; its status line still says "open", which is stale): clean contest on 2026-11-24, 82 runs, 36 arms, sonnet, wide task, cloud. race-short median $0.267 against bare $0.447 (-40%, 5 of 5 right); lean-long $0.299 (-33%). Records: RECEIPT for both, with ranges that touch. Re-read today with benchGHM's rule of 2026-11-27 (dealt chance, `--rent`): race-short 0.0001 and lean-long 0.0 against a 0.05 bar, so both are still RECEIPT. Round 1 rows on the two sheets with the hidden test are void (TESTS.md).
- [18 the stackable brief](18-the-stackable-brief.md) (answered): Max answered its eight questions on 2026-11-24 (at the end of the ticket). Records: grilling, no number.
- [19 small experiments](19-small-experiments.md) (run 2026-11-24): 22 small live experiments, about $1.16 in all. Records: leads, none a bench result; "worth a real piece next": `sugram`, the concise tool shape, the tool cut.
- [21-e0](21-e0.md) (done): 100 bare sessions on the recall sheet, all right, $0.50 list. Records: a measure of the noise (3 against 3 gives 11% false WINs; 5 against 5 gives 0.8%), not a saving.
- [21-e1](21-e1.md) (done 2026-11-24): two earlier harnesses VOID (a session read a predecessor's transcript); the private-tmp harness is the one kept. Records: one memory form costs less NET than every model-written form, and no combination beats its best member on NET cost at the same correctness; no run count in that verdict, so a lead until one is given.
- [21-e2](21-e2.md) (status "run"): 31 questions, two runs; focus against files: 97% fewer tokens, 30 of 31 right against 31, kept. Records: SAVES, two runs, so a lead.
- [21-e3](21-e3.md) (closed 2026-11-24, $2.17 of $8): reader cost on replies Max reads. caveman COSTS (+47% $ on the first reply, costlier in 3 of 4 tasks); ultra TIE on $ and loses facts (7 of 12 must-say against plain's 10 of 12). Records: COSTS and TIE, three runs an arm.
- [21-e7](21-e7.md) (done 2026-11-24): 41 runs, all right, haiku. Every prompt that lists skills is a TIE with plain (cheapest p13 handoff, -11%, inside noise); p07 made 0 Skill calls. Records: TIE.
- [21-e45](21-e45.md) (round 2 stopped on a token budget): receipt-cage costs its own deliverable (kernel plus cage lost 3 of 7 replies to the 30-turn cap). Records: COSTS, round 1 only.
- [21-e68](21-e68.md) (done 2026-11-24): E6, a library skill on one task, three runs an arm: installed -57%, finder -47%, installed with 60 listed -32% against none, every run under every none run. Records: result on that task only (it calls no skill there).
- [21-preset](21-preset.md) (resulted 2026-11-24): ultra-cloud COSTS, +107% on lean-long and +46% on bare, 3 runs an arm, every run above. Records: COSTS.
- [22-race](22-race.md) (done 2026-11-25, stopped at 3 of the planned 5 pairs): budget.fresh's speak never fired in the 21 non-final turns; the ceiling is about 3.5% gross. Records: lead, and this lever alone cannot reach -50%.
- [22-cards](22-cards.md) (open, two waves done): lean stack against bare on seven lookups, haiku, 35 of 35 right, -72% median; wild stack -81%. Records: 5 against 5 certifies two digits. Only lookups: no hard coding, no edits.
- [22-levers](22-levers.md) (open): 19 levers with verdicts, 464 untested; the five-against-five rows are effort low -14%, no thinking -14%, compaction at 5% +13%, and no cache +251% (a control, one run). Records: each verdict OPEN or a control; none load-bearing.
- [22-the-x-stacks](22-the-x-stacks.md) (measured 2026-11-25): x-apex -65% against bare on the wide task, sonnet, 4 of 4 right. Records: winner; its own Next re-runs it on haiku and the long task, so a lead.
- 22-cave (2026-11-27): caveman by hook (`cave.hook micro`), never the plugin always on: in `lean-long` itself
  (Max, option A) and stack `lean-cave`.
- [One open session](36-one-open-session.md): `chain_exam.py --live` runs a test as one open session, not a `--resume` per turn (which re-fired start hooks every turn); the 11-29 reply-style rerun gives the same verdict: lean-long stands.

Two records that disagree with the code, found by ticket 25 (not fixed here, they are in other tickets):
- The receipt rule. benchGHM's `--rent` replaced "every run without costs more than every run with" by a dealt-chance test on 2026-11-27 (the docstring of `rent` in benchGHM.py: Max, 2026-11-27: "Yes replace that rule"). TESTS.md `[rule-win]`, tickets 16, 17, 21, 23 and 23-every-saver still state the old rule.
- The headroom task. TESTS.md `[headroom]` and ticket 23-the-80-playbook give bare haiku 6 of 10 on sheet `783ddb2e9482`. `workshop/bench/usage.txt` has no row with that label, so the figure cannot be checked from the rows.

## Not yet specified (the frontier)

Open tickets, each with its next decider. The frontier is every open, unclaimed ticket whose blockers are all closed.
Claims: `workshop/bench/claimGHM.py` (ticket 25). No claim was on the board when this was written.

| ticket | status | next decider |
|---|---|---|
| 07 the preset draft | open | none written in the ticket |
| 08 implements as arms | open | the first arm in its "Arms to run, best first" list (none measured) |
| 09 plugins proven | open | none written |
| 10 connectors that work | open | none written |
| 10 where the cost goes | open | Max's settings file: both switches off; only Max changes it (its "Next, best first" item 1) |
| 11 the preset census | open | none written |
| 12 start context | open | none written; the 2026-11-25 handoff lists it under "Waiting on Max" |
| 13 languages as stackables | open | none; its 22 strategies are judgment, none measured |
| 14 arms with tools on | open | none written |
| 16 fifty savers | open | the prefix first (cards 4, 5, 6, 8), then re-reads, then turns, then memory |
| 17 the contest | status line says open, body says resulted | the status line is stale; no next decider written |
| 19 the hundred cards | open | 59 cards untouched (22-cards); first wave after 22-cards' hard-coding decider |
| 19 small experiments | run | `sugram`, the concise tool shape, the tool cut measured directly |
| 20 skills on long sessions | open | Max's yes on step 6 (finder line in the standing start; test in 23-the-80-playbook) |
| 21 e2 | run | none written |
| 21 e45 | round 2 stopped | none written; round 2 was stopped on a token-budget call (its own note) |
| 21 syn | open | waits on 20 (blocked-by 17, 20) |
| 21 the usage program | no status line | none written |
| 22 cards | open | a hard coding task with headroom, 5 against 5, lean stack against bare; then a skeptic session against the -72% |
| 22 the great loadout | open | w2: classify each catalogued skill's mechanism; bench one representative per class, 5 against 5 |
| 22 levers | no status line | the thinking and effort trio on the race's long task, 5 against 5, against the same arm without them |
| 22 race | done, stopped at 3 of 5 pairs | a 20-turn sheet at the 300k window when the weekly plan resets; replay `split.py` first |
| 22 the x-stacks | measured | re-run x-apex on haiku and on the long task; leave-one-out `--rent` on x-apex |
| 23 hard | open | a sonnet-lead task with real headroom: bare against the hybrid, 5 against 5 |
| 23 the 80 playbook | open | build step 1, the task with headroom, kept honest (its row is not in usage.txt, see above); then step 2, `route.model` |
| 25 the frontier | open | Max or the integrator: the SessionStart line in `.claude/settings.json`; the receipts column in the map generator; the proof queue (ticket 25, item 5) |

Not yet specified (themes, from the first charting):

## Not yet specified

- Cycles of creation and destruction: sessions in parallel worktrees that build, attack, cut and cultivate a
  preset, and how a cycle decides what survives.
- Cutting GithubMaster's own fat: which pieces, hooks and pages cost more than they save.
- User rules as stackables that keep a project on track, standalone or paired with a preset.
- Harvesting Max's complaints from session transcripts into proposed incidents he approves.
- Memory that lasts a very long project: Graphify, Obsidian, fractal cards and other recall structures,
  added to and reorganised without loss.
- Many agents, models, users and languages on one project.
- GithubMaster as the console for many projects at once.
- How a finished map and its preset are packaged in the downloadable GithubMaster.

## Out of scope

(none yet)
