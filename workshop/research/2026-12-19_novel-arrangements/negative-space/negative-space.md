# negative-space: GHM organized by what is missing

Generated 2026-12-19 03:54 by `negative_space.py` in 0.7s. Picture: `negative-space.html`.

## Inputs
- pieces (installer folders under guards, checks, kits): **438**
- stacks with at least one piece: **44**; pieces in some stack: **333**
- commits read: **1387** (102 touching more than 25 files skipped); pieces changed in a kept commit: **234**; co-changed pairs: **1389** (139 with 2+ shared commits)
- piece words from README/SKILL: 22, from docstrings: 373, none: 43
- weighted edges: **7219**; strong (>= 0.3): **293**; edges carrying stack 3421, change 139, words 4440

## 1. Structural holes: 85 open triads

A-B and B-C strong (>= 0.3), A-C at most 0.05, A and C not variants of one kit. Ranked by the geometric mean of the two strong edges, +25% per extra broker; at most 2 per broker in the top 10.

Signals are stack/change/words for A-B then B-C, each 0..1.

| # | A | broker B | C | strength | signals | brokers | the piece that would close it |
|---|---|---|---|---|---|---|---|
| 1 | `kits/limit/plugins/plugins.lean` | `kits/limit/deny/deny.base` | `kits/limit/skills/skills.skeleton` | 0.60 | 1.0/0.0/0.0; 0.0/1.0/0.0 | 3 | **`kits/plugins/plugins.skills`**: kit that takes what `plugins.lean` holds (plugins) to where `skills.skeleton` acts (skills); today only `deny.base` links them |
| 2 | `kits/limit/plugins/plugins.lean` | `kits/limit/deny/deny.base` | `kits/limit/tools/tools.noskill` | 0.60 | 1.0/0.0/0.0; 0.0/1.0/0.0 | 3 | **`kits/plugins/plugins.tools`**: kit that takes what `plugins.lean` holds (plugins) to where `tools.noskill` acts (tools); today only `deny.base` links them |
| 3 | `checks/sweep/sweep.project` | `kits/find/graphify/graphify.base+repos` | `kits/remember/obsidian/obsidian.base+dash` | 0.62 | 0.0/1.0/0.0; 0.1/1.0/0.0 | 2 | **`kits/layout/layout.obsidian`**: kit that takes what `sweep.project` holds (layout, outside, sweep) to where `obsidian.base+dash` acts (obsidian); today only `graphify.base+repos` links them (via outside, write, config) |
| 4 | `kits/limit/skills/skills.skeleton` | `kits/limit/goal/goal.line` | `kits/remember/shutdown/shutdown.stub` | 0.53 | 0.0/0.7/0.0; 0.8/0.8/0.4 | 2 | **`kits/skills/skills.shutdown`**: kit that takes what `skills.skeleton` holds (skills) to where `shutdown.stub` acts (shutdown, stub, upkeep); today only `goal.line` links them (via goal, shutdown, done) |
| 5 | `kits/limit/tools/tools.noskill` | `kits/limit/goal/goal.line` | `kits/remember/shutdown/shutdown.stub` | 0.49 | 0.0/0.6/0.0; 0.8/0.8/0.4 | 2 | **`kits/tools/tools.shutdown`**: kit that takes what `tools.noskill` holds (tools) to where `shutdown.stub` acts (shutdown, stub, upkeep); today only `goal.line` links them (via goal, shutdown, done) |
| 6 | `kits/limit/skills/skills.skeleton` | `kits/limit/cache/cache.keep` | `kits/shrink/trim/trim.pointer` | 0.46 | 0.0/0.8/0.0; 0.8/0.0/0.0 | 2 | **`kits/skills/skills.cli`**: kit that takes what `skills.skeleton` holds (skills) to where `trim.pointer` acts (cli, pointer, trim); today only `cache.keep` links them (via ask, keep, model) |
| 7 | `kits/remember/memory/memory.errors` | `kits/find/graphify/graphify.base+repos` | `kits/remember/obsidian/obsidian.base+canvas` | 0.57 | 0.0/0.8/0.0; 0.1/1.0/0.2 | 1 | **`kits/atlas/atlas.canvas`**: kit that takes what `memory.errors` holds (atlas, signature, error) to where `obsidian.base+canvas` acts (canvas, draws, obsidian); today only `graphify.base+repos` links them (via graph, graphify, another) |
| 8 | `kits/find/reads/reads.once` | `kits/shrink/trim/trim.diff` | `kits/remember/antigram/antigram.base` | 0.57 | 0.0/0.0/0.9; 0.0/1.0/0.0 | 1 | **`kits/offset/offset.antigram`**: kit that takes what `reads.once` holds (offset, precompact, larger) to where `antigram.base` acts (antigram, signature, lesson); today only `trim.diff` links them (via diff, offset, copy) |
| 9 | `kits/limit/budget/budget.lean` | `kits/limit/tools/tools.noskill` | `kits/limit/deny/deny.base` | 0.55 | 0.1/0.8/0.0; 0.0/1.0/0.0 | 1 | **`kits/thinking/thinking.deny`**: kit that takes what `budget.lean` holds (thinking, effort, lean) to where `deny.base` acts (deny); today only `tools.noskill` links them |
| 10 | `kits/limit/budget/budget.lean` | `kits/limit/tools/tools.noskill` | `kits/limit/skills/skills.skeleton` | 0.55 | 0.1/0.8/0.0; 0.0/1.0/0.0 | 1 | **`kits/thinking/thinking.skills`**: kit that takes what `budget.lean` holds (thinking, effort, lean) to where `skills.skeleton` acts (skills); today only `tools.noskill` links them |

Holes whose two strong edges are led by different signals (e.g. A-B by stack, B-C by co-change): **57** of 85. Holes with both legs from stacks: 0; both from co-change: 26; both from words: 2.

Brokers on the most holes (the only link between many pairs):

- `kits/limit/deny/deny.base`: 20 holes, 14 strong neighbours
- `kits/limit/goal/goal.line`: 17 holes, 13 strong neighbours
- `kits/limit/cache/cache.keep`: 14 holes, 14 strong neighbours
- `kits/find/graphify/graphify.base+repos`: 7 holes, 8 strong neighbours
- `kits/limit/skills/skills.base`: 6 holes, 7 strong neighbours
- `guards/mainpush/mainpush.refuse`: 4 holes, 5 strong neighbours
- `kits/limit/tools/tools.noskill`: 4 holes, 6 strong neighbours
- `kits/limit/wip/wip.cap`: 2 holes, 3 strong neighbours

## 2. Unnamed stacks: 34 groupings no stack names

Concept lattice of 44 stacks x 333 pieces: **97** concepts, 128 cover edges. A concept is a set of pieces plus every stack holding all of them. Listed: 2+ pieces shared by 2+ stacks, not exactly equal to any stack; ranked by stacks x pieces.

1. **`fractal-max`**: 22 pieces, in 2 stacks (knowing, max)  
   `dupes.clones`, `rebuild.island`, `dupes.graph`, `herdr.verbs`, `rebuild.notice`, `fractal.base`, `fractal.herdr`, `fractal.obsidian`, `fractal.rules`, `graphify.base+map`, `cache.keep`, `deny.base`, `goal.line`, `goal.word`, `plugins.lean`, `subagents.base`, `compact.base`, `memory.base`, `obsidian.base+dash`, `shutdown.stub`, `rtk.base`, `trim.pointer`
2. **`fractal-rtk`**: 7 pieces, in 5 stacks (full, knowing, max, recall, swarm)  
   `herdr.verbs`, `fractal.base`, `fractal.rules`, `cache.keep`, `plugins.lean`, `rtk.base`, `trim.pointer`
3. **`fractal-herdr`**: 8 pieces, in 4 stacks (full, knowing, max, swarm)  
   `herdr.verbs`, `fractal.base`, `fractal.herdr`, `fractal.rules`, `cache.keep`, `plugins.lean`, `rtk.base`, `trim.pointer`
4. **`guard-dupes`**: 8 pieces, in 4 stacks (guarded, judged, max, project)  
   `dupes.clones`, `rebuild.island`, `breaker.trip`, `dupes.graph`, `herdr.verbs`, `loop.cycle`, `rebuild.notice`, `rules.base`
5. **`fractal-rtk`**: 8 pieces, in 4 stacks (knowing, max, recall, swarm)  
   `herdr.verbs`, `fractal.base`, `fractal.rules`, `cache.keep`, `deny.base`, `plugins.lean`, `rtk.base`, `trim.pointer`
6. **`dupes-island`**: 5 pieces, in 6 stacks (full, guarded, judged, knowing, max, project)  
   `dupes.clones`, `rebuild.island`, `dupes.graph`, `herdr.verbs`, `rebuild.notice`
7. **`fractal-herdr`**: 9 pieces, in 3 stacks (knowing, max, swarm)  
   `herdr.verbs`, `fractal.base`, `fractal.herdr`, `fractal.rules`, `cache.keep`, `deny.base`, `plugins.lean`, `rtk.base`, `trim.pointer`
8. **`goal-shutdown`**: 5 pieces, in 5 stacks (frugal, full, knowing, loom, max)  
   `graphify.base+map`, `goal.line`, `plugins.lean`, `memory.base`, `shutdown.stub`
9. **`goal-shutdown`**: 6 pieces, in 4 stacks (frugal, knowing, loom, max)  
   `graphify.base+map`, `deny.base`, `goal.line`, `plugins.lean`, `memory.base`, `shutdown.stub`
10. **`rtk-herdr`**: 3 pieces, in 7 stacks (full, knowing, lean, max, recall, swarm, talk)  
   `herdr.verbs`, `plugins.lean`, `rtk.base`
11. **`guard-edit`**: 10 pieces, in 2 stacks (foolproof, max)  
   `breaker.trip`, `cut.ask`, `envdump.refuse`, `guard.curlpipe`, `guard.injection`, `loop.cycle`, `rules.base`, `secrets.write`, `savepoint.prompt`, `bisect.gallop`
12. **`guard-curl`**: 6 pieces, in 3 stacks (foolproof, max, safe)  
   `cut.ask`, `envdump.refuse`, `guard.curlpipe`, `guard.injection`, `rules.base`, `secrets.write`

## 3. Islands: 79 of 438 pieces in no stack and no co-change

By group: kits 72, checks 6, guards 1. Of them 70 changed in no kept commit at all.

Kits with the most islands: `kits/test/lift` 9, `kits/limit/cache` 7, `kits/remember/sleep` 7, `kits/find/index` 6, `kits/limit/spend` 5, `kits/find/recall` 4, `kits/find/route` 4, `kits/limit/budget` 4

- `checks/claims/claims.laws`
- `checks/gate/gate.still`
- `checks/guard/guard.canary`
- `checks/law/law.edge`
- `checks/nap/nap.gitgc`
- `checks/nap/nap.stale`
- `guards/guard/guard.fence`
- `kits/find/graphify/graphify.nomcp`
- `kits/find/index/index.changed`
- `kits/find/index/index.chunks`
- `kits/find/index/index.merge`
- `kits/find/index/index.seal`
- `kits/find/index/index.sections`
- `kits/find/index/index.sugram`
- `kits/find/reads/reads.fence`
- `kits/find/reads/reads.once`
- `kits/find/reads/reads.outline`
- `kits/find/recall/recall.edges`
- `kits/find/recall/recall.pack`
- `kits/find/recall/recall.seen`
- `kits/find/recall/recall.walk`
- `kits/find/route/route.bargain`
- `kits/find/route/route.cardpatch`
- `kits/find/route/route.dispatch`
- `kits/find/route/route.ladder`
- `kits/guide/start/start.layers`
- `kits/limit/budget/budget.forecast`
- `kits/limit/budget/budget.stop`
- `kits/limit/budget/budget.thermostat`
- `kits/limit/budget/budget.tide`
- `kits/limit/cache/cache.churn`
- `kits/limit/cache/cache.depth`
- `kits/limit/cache/cache.gap`
- `kits/limit/cache/cache.order`
- `kits/limit/cache/cache.proof`
- `kits/limit/cache/cache.resetlog`
- `kits/limit/cache/cache.unused`
- `kits/limit/plugins/plugins.on`
- `kits/limit/run/run.long`
- `kits/limit/spend/spend.attrib`
- `kits/limit/spend/spend.burn`
- `kits/limit/spend/spend.halfway`
- `kits/limit/spend/spend.perturn`
- `kits/limit/spend/spend.tags`
- `kits/limit/switchboard/switchboard.base`
- `kits/limit/tools/tools.cloudcut`
- `kits/limit/tools/tools.codemode`
- `kits/remember/compact/compact.haiku`
- `kits/remember/keel/keel.os`
- `kits/remember/memory/memory.boxes`
- `kits/remember/memory/memory.decay`
- `kits/remember/packet/packet.brief`
- `kits/remember/packet/packet.fix`
- `kits/remember/packet/packet.parity`
- `kits/remember/sleep/sleep.brief`
- `kits/remember/sleep/sleep.cards`
- `kits/remember/sleep/sleep.fold`
- `kits/remember/sleep/sleep.handoff`
- `kits/remember/sleep/sleep.index`
- `kits/remember/sleep/sleep.preanswer`
- `kits/remember/sleep/sleep.runner`
- `kits/shrink/briefs/briefs.style`
- `kits/shrink/trim/trim.rare`
- `kits/shrink/trim/trim.search`
- `kits/shrink/trim/trim.shellonce`
- `kits/test/lab/lab.codebook`
- `kits/test/lab/lab.lex`
- `kits/test/ledger/ledger.asof`
- `kits/test/lift/lift.antigram`
- `kits/test/lift/lift.cage`
- `kits/test/lift/lift.delta`
- `kits/test/lift/lift.marks`
- `kits/test/lift/lift.numbers`
- `kits/test/lift/lift.second`
- `kits/test/lift/lift.spark`
- `kits/test/lift/lift.tests`
- `kits/test/lift/lift.todo`
- `kits/watch/meter/meter.glance`
- `kits/watch/meter/meter.spark`
