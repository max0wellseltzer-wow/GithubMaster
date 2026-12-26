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
- [Usage measures](01-usage-measures.md): one `-p` JSON run and the transcripts give tokens, cost, time and compactions; plan use comes from the status line's limit log, which already exists.
- [Tools not used yet](05-tools-not-used-yet.md): measure Token Optimizer first, then Codex, pyright-lsp and ast-grep; none has a measured saving.
- [Measuring harness](06-measuring-harness.md): `benchGHM.py --exam --arm`; on short recall, solo-recall cost more than no preset (35% more cache read, 2.4x the time), one run each. On the long task, which compacted three times in both arms, both passed and solo-recall cost 23% less
  at list price but took 1.8x as long, and its fractal-out/ folder fails Autotrade.3's filing check.
- [Where the cost goes](10-where-the-cost-goes.md): on Max's real transcripts, 10.4% of all cost (25.5% of the last 14 days) was conversations left an hour and written again, with compaction switched off in his settings; `compact.window` turns it on with a window of 300,000, seen live to fire at 271,080.
- [Every saver saved](23-every-saver-saved.md): every technique from the handoffs and tickets 01-22 in one table, by verdict, with its install command; 34 pieces no command installed are in five new stacks (rhythm, meters, quality, memory-lab, toolbox).
- [24-lead-helpers-measured](24-lead-helpers-measured.md): lead-helpers does not pay as shipped (-1% vs bare, 0 helpers in 6 runs): moved to experiments/helpers/; several folders -> lean-long (-29%)
- [TOLL and REPAY](25-toll-and-repay.md): 77 arms on the long task; only the 5-minute cache wins, on runs nobody pauses (lean-short, -27%); not for cloud sessions with a person in them (+17%).
- [REPAY under compaction](26-repay-under-compaction.md): a task that compacts 5-9 times; compact.indra saves 19%; the read ledger costs (its recall feeds the next compaction).
- [One open session](36-one-open-session.md): `chain_exam.py --live` runs a test as one open session, not a `--resume` per turn (which re-fired start hooks every turn); the 11-29 reply-style rerun gives the same verdict: lean-long stands.
- [Eight tasks](36-eight-tasks.md): the bench sees savings over about 15% only (--power); --keys and a preflight stop broken keys; budget.plan tells every session the week's usage; tickets.py gives the next free number; a long cloud session ran with no GithubMaster settings, 29% of its bill was waking after an hour.
- [20-skills-on-long-sessions](20-skills-on-long-sessions.md): All named skills and dozens more were tested on the long task: none beat lean-long, so step 6 had no winner to add and nothing waits on Max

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
