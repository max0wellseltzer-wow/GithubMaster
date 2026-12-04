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
- [TOLL and REPAY](25-toll-and-repay.md): 77 arms on the long task; only the 5-minute cache wins, on runs nobody pauses (lean-short, -27%); not for cloud sessions with a person in them (+17%).
- [REPAY under compaction](26-repay-under-compaction.md): a task that compacts 5-9 times; compact.indra saves 19%; the read ledger costs (its recall feeds the next compaction).
- [One open session](36-one-open-session.md): `chain_exam.py --live` runs a test as one open session, not a `--resume` per turn (which re-fired start hooks every turn); the 11-29 reply-style rerun gives the same verdict: lean-long stands.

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
