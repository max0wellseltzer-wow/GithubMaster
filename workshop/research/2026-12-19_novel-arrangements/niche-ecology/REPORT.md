# niche-ecology: 438 species, 263 live in a hook niche, 40 niches occupied

Read from loadout/**/install.py on 2026-12-19; git births for 438 species (first 2026-11-27, median 2026-12-04, newest quarter from 2026-12-13; 104 renames followed); start-byte ledger rows mapped for 4 species.

Species with no hook niche (script-only or settings-only pieces): 175
Species whose niche came only from a loose event list (less sure): 6

## Ponds by event (species per event)

| event | species |
|---|---|
| SessionStart | 89 |
| UserPromptSubmit | 58 |
| PreToolUse | 54 |
| PostToolUse | 64 |
| PostToolUseFailure | 5 |
| Stop | 58 |
| SubagentStart | 6 |
| SubagentStop | 4 |
| PreCompact | 18 |
| SessionEnd | 6 |
| PreModelSwitch | 1 |
| PermissionRequest | 0 |
| Notification | 0 |
| PostCompact | 0 |
| StopFailure | 0 |
| InstructionsLoaded | 0 |
| ConfigChange | 0 |
| WorktreeCreate | 0 |
| WorktreeRemove | 0 |
| TeammateIdle | 0 |
| TaskCompleted | 0 |
| git | 2 |

Empty event niches: PermissionRequest, Notification, PostCompact, StopFailure, InstructionsLoaded, ConfigChange, WorktreeCreate, WorktreeRemove, TeammateIdle, TaskCompleted

## Crowded niches (fine grain: event + one matcher token)

| niche | species | founder (oldest) | newest | +wildcard dwellers |
|---|---|---|---|---|
| SessionStart | 89 | cache.lint 2026-11-27 | start.layers 2026-12-18 |  |
| Stop | 58 | budget.bill 2026-11-27 | protocol.style 2026-12-18 |  |
| UserPromptSubmit | 58 | budget.meter 2026-11-27 | keel.os 2026-12-18 |  |
| PostToolUse:Bash | 37 | breaker.trip 2026-11-27 | law.edge 2026-12-18 | 11 |
| PreToolUse:Bash | 22 | breaker.trip 2026-11-27 | guard.grades 2026-12-16 | 6 |
| PostToolUse:PowerShell | 21 | breaker.trip 2026-11-27 | trim.shellonce 2026-12-13 | 11 |
| PreToolUse:Write | 18 | dupes.graph 2026-11-27 | guard.grades 2026-12-16 | 6 |
| PreCompact | 18 | compact.base 2026-11-27 | route.stamp 2026-12-13 |  |
| PreToolUse:MultiEdit | 16 | dupes.graph 2026-11-27 | guard.fence 2026-12-18 | 6 |
| PreToolUse:Edit | 16 | dupes.graph 2026-11-27 | guard.fence 2026-12-18 | 6 |
| PostToolUse:Edit | 15 | breaker.trip 2026-11-27 | law.edge 2026-12-18 | 11 |
| PostToolUse:Write | 15 | breaker.trip 2026-11-27 | law.edge 2026-12-18 | 11 |
| PostToolUse:MultiEdit | 13 | breaker.trip 2026-11-27 | law.edge 2026-12-18 | 11 |
| PostToolUse:* | 11 | index.bloom 2026-11-27 | timebox.turns 2026-12-18 |  |
| PreToolUse:Read | 8 | reads.outline 2026-11-27 | reads.deckx 2026-12-18 | 6 |
| PostToolUse:Read | 7 | reads.once 2026-11-27 | spend.subagent 2026-12-13 | 11 |
| SessionEnd | 6 | shutdown.stub 2026-11-27 | sleep.runner 2026-12-13 |  |
| PreToolUse:* | 6 | loop.cycle 2026-11-27 | spend.abort 2026-12-13 |  |
| SubagentStart | 6 | caveman.core 2026-11-27 | subagents.base 2026-11-27 |  |
| PostToolUse:NotebookEdit | 5 | breaker.trip 2026-11-27 | keel.os 2026-12-18 | 11 |
| PreToolUse:NotebookEdit | 5 | layout.project 2026-11-27 | guard.grades 2026-12-16 | 6 |
| PreToolUse:PowerShell | 4 | breaker.trip 2026-11-27 | antigram.base 2026-11-30 | 6 |
| PostToolUseFailure:Bash | 4 | breaker.trip 2026-11-27 | tests.flaky 2026-11-30 | 0 |
| PostToolUse:Grep | 4 | reads.search 2026-11-28 | trim.search 2026-12-13 | 11 |
| PostToolUse:Glob | 4 | reads.search 2026-11-28 | trim.search 2026-12-13 | 11 |

Empty tool niches under PreToolUse (no species names the tool; wildcard dwellers there anyway: 6): WebSearch, Agent, TodoWrite, Skill
Empty tool niches under PostToolUse (no species names the tool; wildcard dwellers there anyway: 11): WebFetch, WebSearch, Agent, TodoWrite, Skill

## Ponds filling up (species born per week, cumulative; week starts Monday)

- SessionStart: 11-23 +48=48 | 11-30 +11=59 | 12-07 +27=86 | 12-14 +3=89
- Stop: 11-23 +18=18 | 11-30 +11=29 | 12-07 +25=54 | 12-14 +4=58
- UserPromptSubmit: 11-23 +25=25 | 11-30 +14=39 | 12-07 +18=57 | 12-14 +1=58
- PostToolUse:Bash: 11-23 +20=20 | 11-30 +2=22 | 12-07 +13=35 | 12-14 +2=37
- PreToolUse:Bash: 11-23 +8=8 | 11-30 +5=13 | 12-07 +8=21 | 12-14 +1=22

Born on the first day any install.py is in history (2026-11-27): 102 of 438 (older pieces are dated by that day)

Overlap: 8270 of 34453 species pairs share a niche; 1824 pairs have identical niche sets (Jaccard 1); mean Pianka over sharing pairs 0.66

## Guilds (species with the exact same niche set: competitive exclusion says few survive)

- **SessionStart** (37): acupuncturist.base, chain.start, coroner.base, doctor.base, pharmacist.base, somnologist.base, firstlook.refs, fractal.base, graphify.base, graphify.base+map, index.finder, index.seal, recall.diffnote, recent.files, start.layers, cache.blame, cache.depth, cache.lint, cache.mcporder, cache.resume, cache.startpack, skills.base, skills.forced, memory.graph, memory.indra, memory.tiers, obsidian.base, obsidian.base+canvas, packet.stale, briefs.base, lab.codebook, lift.spark, tests.lastfail, tests.prefetch, watch.ci, watch.swallowed, watch.todos
- **Stop** (34): assay.order, claims.answers, claims.confess, claims.files, claims.laws, claims.numbers, claims.tests, gate.still, nap.links, review.diff, recall.cited, protocol.style, breath.commit, budget.bill, budget.cap, budget.conductor, budget.fresh, cache.handoff, spend.attrib, spend.perturn, compact.seal, handoff.census, handoff.redact, memory.cloud, shutdown.mine, shutdown.stub+ask, deep.check, lift.numbers, lift.second, lift.skips, lift.softgap, lift.tests, lift.todo, watch.selfmood
- **UserPromptSubmit** (26): index.defs, index.sections, recall.again, recall.focus, route.focus, route.nerve, route.reflex, guide.brace, guide.steps, guide.terms, budget.price, budget.thermostat, budget.tide, budget.window, cache.price, cache.tail, goal.four, goal.word, run.hint, run.long, spend.burn, timebox.minutes, compact.haiku, decide.voice, savepoint.prompt, watch.mood
- **SessionStart + UserPromptSubmit** (9): budget.plan, scope.onething, capsule.date, decide.feedback, decide.log, memory.fractal, packet.fix, prompts.log, caveman.steps
- **PostToolUse:Bash + PostToolUse:PowerShell** (9): ansi.strip, json.skeleton, trace.frames, trim.blob, trim.install, trim.pointer, trim.quiet, trim.shell, stop.decider
- **SessionStart + Stop** (8): sweep.hookfiles, cache.proof, obsidian.inbox, packet.delta, packet.receipts, packet.state, ledger.drift, watch.since
- **PostToolUse:Bash** (8): sweep.pycache, recall.antigen, recipe.bash, rescue.reflog, trim.ansi, trim.headtail, trim.retry, lift.budget
- **PreToolUse:Bash** (8): guard.curlpipe, guard.forcepush, guard.rmroot, guard.running, mainpush.refuse, paidfuse.fuse, index.fence, lift.antigram
- **Stop + UserPromptSubmit** (7): nap.gap, nap.outside, budget.meter, cache.gap, memory.recipes, lift.decider, watch.merge
- **PostToolUse:*** (7): guard.injection, recall.seen, route.stoploss, spend.halfway, timebox.turns, tools.codemode, watch.silence
- **PostToolUse:Edit + PostToolUse:MultiEdit + PostToolUse:Write** (5): docs.commands, coupling.git, tests.autotest, tests.syntax, watch.design
- **PreToolUse:Edit + PreToolUse:MultiEdit + PreToolUse:Write** (5): bigwrite.cap, dupes.graph, wip.cap, undo.edit, lift.marks

## Closest competitors among multi-niche species (Pianka, then shared niches)

| A | B | Pianka | Jaccard | shared |
|---|---|---|---|---|
| guard.grades | dry.switch | 1.00 | 1.00 | PreToolUse:Bash, PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:NotebookEdit, PreToolUse:Write |
| trim.novel | trim.same | 1.00 | 1.00 | PostToolUse:Bash, PostToolUse:PowerShell, PreCompact, SessionStart |
| docs.commands | coupling.git | 1.00 | 1.00 | PostToolUse:Edit, PostToolUse:MultiEdit, PostToolUse:Write |
| docs.commands | tests.autotest | 1.00 | 1.00 | PostToolUse:Edit, PostToolUse:MultiEdit, PostToolUse:Write |
| docs.commands | tests.syntax | 1.00 | 1.00 | PostToolUse:Edit, PostToolUse:MultiEdit, PostToolUse:Write |
| docs.commands | watch.design | 1.00 | 1.00 | PostToolUse:Edit, PostToolUse:MultiEdit, PostToolUse:Write |
| bigwrite.cap | dupes.graph | 1.00 | 1.00 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write |
| bigwrite.cap | wip.cap | 1.00 | 1.00 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write |
| bigwrite.cap | undo.edit | 1.00 | 1.00 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write |
| bigwrite.cap | lift.marks | 1.00 | 1.00 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write |
| dupes.graph | wip.cap | 1.00 | 1.00 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write |
| dupes.graph | undo.edit | 1.00 | 1.00 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write |
| dupes.graph | lift.marks | 1.00 | 1.00 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write |
| coupling.git | tests.autotest | 1.00 | 1.00 | PostToolUse:Edit, PostToolUse:MultiEdit, PostToolUse:Write |
| coupling.git | tests.syntax | 1.00 | 1.00 | PostToolUse:Edit, PostToolUse:MultiEdit, PostToolUse:Write |
| coupling.git | watch.design | 1.00 | 1.00 | PostToolUse:Edit, PostToolUse:MultiEdit, PostToolUse:Write |
| reads.once | trim.diff | 1.00 | 1.00 | PostToolUse:Read, PreCompact, SessionStart |
| wip.cap | undo.edit | 1.00 | 1.00 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write |
| wip.cap | lift.marks | 1.00 | 1.00 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write |
| undo.edit | lift.marks | 1.00 | 1.00 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write |

## Keystone species (in most of the 44 stacks)

| species | stacks | presets | niches | start bytes |
|---|---|---|---|---|
| kits/limit/deny/deny.base | 6 | 210 | - |  |
| guards/herdr/herdr.verbs | 5 | 2 | PreToolUse:Bash, PreToolUse:PowerShell |  |
| kits/limit/plugins/plugins.lean | 4 | 204 | - |  |
| kits/shrink/trim/trim.pointer | 4 | 201 | PostToolUse:Bash, PostToolUse:PowerShell |  |
| kits/limit/cache/cache.keep | 4 | 195 | PreModelSwitch |  |
| kits/remember/packet/packet.state | 4 | 192 | SessionStart, Stop |  |
| kits/limit/goal/goal.line | 4 | 25 | PreCompact, SessionStart, UserPromptSubmit |  |
| kits/remember/shutdown/shutdown.stub | 4 | 20 | PreCompact, SessionEnd, SessionStart |  |
| kits/find/fractal/fractal.base | 3 | 187 | SessionStart | 1248 |
| kits/find/fractal/fractal.rules | 3 | 180 | - |  |
| kits/find/graphify/graphify.base | 3 | 176 | SessionStart |  |
| kits/shrink/rtk/rtk.base | 3 | 167 | PreToolUse:Bash, SessionStart |  |
| kits/remember/memory/memory.base | 3 | 19 | PreToolUse:Edit, PreToolUse:MultiEdit, PreToolUse:Write, SessionStart | 1168 |
| kits/find/fractal/fractal.herdr | 3 | 8 | - |  |
| kits/shrink/trim/trim.same | 3 | 5 | PostToolUse:Bash, PostToolUse:PowerShell, PreCompact, SessionStart |  |

Species in no stack and no preset (seed bank): 78 of 438
  of which hooked (would crowd a niche if planted): 40

## Invasive species (born 2026-12-13 or later; every niche already held 3+, one held 10+; it opened no new ground)

- start.layers (2026-12-18; stacks 0): SessionStart had 86
- cache.startpack (2026-12-18; stacks 0): SessionStart had 86
- keel.os (2026-12-18; stacks 0): SessionStart had 86, UserPromptSubmit had 57, Stop had 55, PostToolUse:Bash had 35, PostToolUse:Edit had 13, PostToolUse:Write had 13, PostToolUse:MultiEdit had 11, PostToolUse:NotebookEdit had 4
- firstlook.refs (2026-12-13; stacks 1): SessionStart had 60
- index.finder (2026-12-13; stacks 1): SessionStart had 60
- index.seal (2026-12-13; stacks 0): SessionStart had 60
- recall.diffnote (2026-12-13; stacks 1): SessionStart had 60
- route.stamp (2026-12-13; stacks 1): SessionStart had 60, PreCompact had 13
- cache.blame (2026-12-13; stacks 0): SessionStart had 60
- cache.depth (2026-12-13; stacks 0): SessionStart had 60
- cache.mcporder (2026-12-13; stacks 1): SessionStart had 60
- cache.proof (2026-12-13; stacks 0): SessionStart had 60, Stop had 30
- cache.resetlog (2026-12-13; stacks 0): SessionStart had 60, PreCompact had 13
- cache.resume (2026-12-13; stacks 1): SessionStart had 60
- scope.onething (2026-12-13; stacks 1): SessionStart had 60, UserPromptSubmit had 41
- compact.lossdiff (2026-12-13; stacks 1): SessionStart had 60, PreCompact had 13
- decide.feedback (2026-12-13; stacks 1): SessionStart had 60, UserPromptSubmit had 41
- packet.fix (2026-12-13; stacks 0): SessionStart had 60, UserPromptSubmit had 41
- packet.scar (2026-12-13; stacks 1): SessionStart had 60, PostToolUse:Bash had 22
- packet.stale (2026-12-13; stacks 1): SessionStart had 60
- savepoint.autosave (2026-12-13; stacks 1): SessionStart had 60, Stop had 30, PostToolUse:Edit had 9, PostToolUse:Write had 9, PostToolUse:MultiEdit had 9, PostToolUse:NotebookEdit had 3
- trim.chunkptr (2026-12-13; stacks 1): SessionStart had 60, PostToolUse:* had 4
- trim.rare (2026-12-13; stacks 0): SessionStart had 60, PostToolUse:Bash had 22, PostToolUse:PowerShell had 18
- trim.search (2026-12-13; stacks 0): SessionStart had 60, PostToolUse:Bash had 22, PostToolUse:PowerShell had 18, PostToolUse:Grep had 3, PostToolUse:Glob had 3
- trim.shellonce (2026-12-13; stacks 0): SessionStart had 60, PostToolUse:Bash had 22, PostToolUse:PowerShell had 18
- lab.codebook (2026-12-13; stacks 0): SessionStart had 60
- ledger.drift (2026-12-13; stacks 1): SessionStart had 60, Stop had 30
- lift.spark (2026-12-13; stacks 0): SessionStart had 60
- claims.laws (2026-12-18; stacks 0): Stop had 55
- protocol.style (2026-12-18; stacks 1): Stop had 55
- claims.confess (2026-12-14; stacks 1): Stop had 54
- nap.gap (2026-12-13; stacks 1): UserPromptSubmit had 41, Stop had 30
- nap.outside (2026-12-13; stacks 1): UserPromptSubmit had 41, Stop had 30
- index.sections (2026-12-13; stacks 0): UserPromptSubmit had 41
- budget.thermostat (2026-12-13; stacks 0): UserPromptSubmit had 41
- budget.tide (2026-12-13; stacks 0): UserPromptSubmit had 41
- cache.gap (2026-12-13; stacks 0): UserPromptSubmit had 41, Stop had 30
- goal.four (2026-12-13; stacks 1): UserPromptSubmit had 41
- run.hint (2026-12-13; stacks 1): UserPromptSubmit had 41
- run.long (2026-12-13; stacks 0): UserPromptSubmit had 41
- spend.burn (2026-12-13; stacks 0): UserPromptSubmit had 41
- compact.haiku (2026-12-13; stacks 0): UserPromptSubmit had 41
- decide.voice (2026-12-13; stacks 1): UserPromptSubmit had 41
- law.edge (2026-12-18; stacks 0): PostToolUse:Bash had 35, PostToolUse:Edit had 13, PostToolUse:Write had 13, PostToolUse:MultiEdit had 11
- assay.order (2026-12-13; stacks 1): Stop had 30
- claims.numbers (2026-12-13; stacks 1): Stop had 30
- gate.still (2026-12-13; stacks 0): Stop had 30
- nap.links (2026-12-13; stacks 1): Stop had 30
- recall.cited (2026-12-13; stacks 1): Stop had 30
- budget.stop (2026-12-13; stacks 0): Stop had 30, PreToolUse:* had 4
- spend.attrib (2026-12-13; stacks 0): Stop had 30
- spend.perturn (2026-12-13; stacks 0): Stop had 30
- handoff.census (2026-12-13; stacks 1): Stop had 30
- handoff.redact (2026-12-13; stacks 1): Stop had 30
- lift.cage (2026-12-13; stacks 0): Stop had 30, PostToolUse:Bash had 22
- lift.ledger (2026-12-13; stacks 1): Stop had 30, PostToolUse:Bash had 22
- lift.numbers (2026-12-13; stacks 0): Stop had 30
- lift.second (2026-12-13; stacks 0): Stop had 30
- lift.skips (2026-12-13; stacks 1): Stop had 30
- lift.softgap (2026-12-13; stacks 1): Stop had 30
- lift.tests (2026-12-13; stacks 0): Stop had 30
- lift.todo (2026-12-13; stacks 0): Stop had 30
- recall.antigen (2026-12-13; stacks 1): PostToolUse:Bash had 22
- trim.ansi (2026-12-13; stacks 1): PostToolUse:Bash had 22
- trim.headtail (2026-12-13; stacks 1): PostToolUse:Bash had 22
- trim.retry (2026-12-13; stacks 1): PostToolUse:Bash had 22
- lift.budget (2026-12-13; stacks 1): PostToolUse:Bash had 22
- guard.grades (2026-12-16; stacks 1): PreToolUse:Bash had 21, PreToolUse:Write had 17, PreToolUse:MultiEdit had 14, PreToolUse:Edit had 14, PreToolUse:NotebookEdit had 4
- guard.fence (2026-12-18; stacks 0): PreToolUse:MultiEdit had 15, PreToolUse:Edit had 15
- lift.marks (2026-12-13; stacks 0): PreToolUse:Write had 15, PreToolUse:MultiEdit had 12, PreToolUse:Edit had 12
- guard.curlpipe (2026-12-13; stacks 2): PreToolUse:Bash had 14
- guard.forcepush (2026-12-13; stacks 1): PreToolUse:Bash had 14
- guard.rmroot (2026-12-13; stacks 1): PreToolUse:Bash had 14
- guard.running (2026-12-13; stacks 1): PreToolUse:Bash had 14
- index.fence (2026-12-13; stacks 0): PreToolUse:Bash had 14
- lift.antigram (2026-12-13; stacks 0): PreToolUse:Bash had 14
- recall.pinned (2026-12-13; stacks 1): PreCompact had 13
- compact.young (2026-12-13; stacks 1): PreCompact had 13
- timebox.turns (2026-12-18; stacks 0): PostToolUse:* had 10

Invasives: 79 of 109 young hooked species opened no new niche; in a stack: 42

## Pioneers (first species into a niche after 2026-11-27)

- reads.search (2026-11-28): PostToolUse:Glob, PostToolUse:Grep
- recall.absent (2026-11-28): PostToolUse:Glob, PostToolUse:Grep, PostToolUseFailure:Read
- trim.paths (2026-11-28): PostToolUse:Glob, PostToolUse:Grep
- mainpush.githook (2026-12-04): git:pre-push
- secrets.githook (2026-12-04): git:pre-commit
- guide.yes (2026-12-05): PreToolUse:AskUserQuestion, PreToolUse:ExitPlanMode
- route.delegid (2026-12-13): PreToolUse:Task
- route.dupspawn (2026-12-13): PreToolUse:Task
- route.pastecap (2026-12-13): PreToolUse:Task
- route.reader (2026-12-13): PreToolUse:Task
- budget.spend (2026-12-13): PreToolUse:WebFetch, PreToolUse:mcp__.*
- deny.junk (2026-12-13): PreToolUse:Glob, PreToolUse:Grep
- deny.widesearch (2026-12-13): PreToolUse:Glob, PreToolUse:Grep
- spend.subagent (2026-12-13): PostToolUse:Task
- trim.jsonkeys (2026-12-13): PostToolUse:mcp__.*

Pioneers: 15 species founded a niche after the first day

## Food web: who installs whom (find_piece edges: 35)

- index.chunk is pulled in by 3: index.chunks, trim.chunkptr, trim.shellonce
- recall.pack is pulled in by 3: index.finder, index.sections, recall.edges
- reads.outline is pulled in by 2: reads.budget, trim.shell
- budget.bill is pulled in by 2: cache.probe, compact.seal
- tools.unused is pulled in by 2: skills.shelf, tools.connectors
- tools.lean is pulled in by 2: tools.core, tools.unused
- index.chunks is pulled in by 2: trim.chunkptr, trim.shellonce
- gate.base is pulled in by 2: golden.snap, ledger.cite
- page.stranger is pulled in by 2: page.cta, page.ship
- graphify.base is pulled in by 1: graphify.base+map
- index.hash is pulled in by 1: index.changed
- index.sections is pulled in by 1: index.finder

Food web: 35 install edges; 24 species are pulled in by another

## Fundamental vs realized niche in this workspace (36 species live here)

Fundamental = what install.py declares; realized = where this folder's settings actually run its scripts.

- gate.base declared but not running in: PreToolUse:Bash
- recall.ledger declared but not running in: UserPromptSubmit
- compact.rejected running where its install.py did not say: Stop

This workspace: 36 hooked species live; 2 run in fewer niches than declared, 1 in more

## Start bytes per species (largest one start in the ledger)

- fractal.base: 1248
- memory.base: 1168
- graphify.base+map: 919
- compact.rejected: 197

Start bytes (ledger): fractal.base 1248, memory.base 1168, graphify.base+map 919, compact.rejected 197

_Run time 0.5s._
