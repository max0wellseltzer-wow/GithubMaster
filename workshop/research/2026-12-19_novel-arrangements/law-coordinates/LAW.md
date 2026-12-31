# law-coordinates: GHM on a grid of its own laws

Pieces placed: 494 (56 bench, 42 check, 23 guard, 373 kit). Articles: 18. Holder lines in CONSTITUTION.md: 50.

Evidence: holder = a file of the piece is named in CONSTITUTION.md; cited = its text says 'Article N'; keyword = its text matches the article's own word fingerprint (score >= 0.30, >= 3 words, one of them a title word).

## Article x moment grid (pieces per cell; a piece counts once per article and per moment it wires)

| article | start | prompt | before tool | after tool | stop | end | offline | pieces | holder | cited | keyword |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0. This constitution holds itself. | . | . | . | 1 | . | . | 4 | 5 | 2 | 0 | 3 |
| 1. Claim only what you checked. | 8 | 7 | 3 | 2 | 18 | 2 | 33 | 60 | 4 | 0 | 56 |
| 2. Pieces add; they never take away. | 10 | 10 | 3 | 3 | 14 | 2 | 30 | 61 | 0 | 0 | 61 |
| 3. Nothing is trusted until it is proved to stack. | 4 | 6 | 4 | 3 | 6 | . | 42 | 60 | 2 | 0 | 58 |
| 4. A cheap wrong answer is a loss, never a saving. | 1 | 3 | . | 1 | 3 | . | 41 | 46 | 2 | 1 | 43 |
| 5. A change is a bet, written before it is made, and the evidence settles it. | . | . | . | . | . | . | 3 | 3 | 1 | 1 | 1 |
| 6. Noise is not signal. | . | . | . | . | . | . | 6 | 6 | 2 | 0 | 4 |
| 7. A fix shaped to the test is not a fix. | 4 | 6 | 1 | 2 | 3 | . | 22 | 36 | 1 | 0 | 35 |
| 8. Evidence expires when the thing it measured changes. | . | 3 | 1 | 1 | 1 | . | 13 | 17 | 3 | 1 | 13 |
| 9. The bench spends where knowing is cheapest. | . | . | . | . | . | . | 4 | 4 | 1 | 0 | 3 |
| 10. Nothing is built twice. | 21 | 12 | 11 | 14 | 22 | 1 | 66 | 121 | 2 | 1 | 118 |
| 11. Every token is rent. | 3 | 1 | 2 | 3 | 4 | 1 | 10 | 21 | 3 | 0 | 18 |
| 12. What cannot be taken back is asked first. | 4 | 7 | 6 | 3 | 9 | . | 26 | 45 | 2 | 2 | 41 |
| 13. One folder, one writer. | 13 | 11 | 11 | 8 | 17 | 2 | 35 | 75 | 1 | 0 | 74 |
| 14. A loop is stopped, not watched. | 2 | 5 | 4 | 3 | 7 | 1 | 12 | 26 | 2 | 0 | 24 |
| 15. Every real mistake becomes a test. | 4 | 1 | 3 | 1 | 3 | . | 10 | 19 | 2 | 0 | 17 |
| 16. Max's own words outrank the tools' rules; the newest correction wins. | 1 | 2 | . | . | 1 | . | 8 | 11 | 1 | 0 | 10 |
| 17. GithubMaster is judged from outside. | . | 1 | 1 | . | . | . | 3 | 5 | 2 | 0 | 3 |
| (all pieces at this moment) | 74 | 47 | 50 | 54 | 69 | 7 | 274 | | | | |

## The same grid, strong evidence only (holder or citation; no word likeness)

| article | start | prompt | before tool | after tool | stop | end | offline |
|---|---|---|---|---|---|---|---|
| 0. This constitution holds itself. | . | . | . | . | . | . | checkupGHM, heardGHM |
| 1. Claim only what you checked. | . | . | . | . | claims.answers, claims.files, claims.tests | . | checkupGHM |
| 2. Pieces add; they never take away. | . | . | . | . | . | . | . |
| 3. Nothing is trusted until it is proved to stack. | . | . | . | . | . | . | benchGHM, checkupGHM |
| 4. A cheap wrong answer is a loss, never a saving. | . | . | . | . | . | . | armsGHM, nextGHM, retireGHM |
| 5. A change is a bet, written before it is made, and the evidence settles it. | . | . | . | . | . | . | evolveGHM, retireGHM |
| 6. Noise is not signal. | . | . | . | . | . | . | benchGHM, evolveGHM |
| 7. A fix shaped to the test is not a fix. | . | . | . | . | . | . | evolveGHM |
| 8. Evidence expires when the thing it measured changes. | . | . | . | . | . | . | benchGHM, nextGHM, retireGHM, stampGHM |
| 9. The bench spends where knowing is cheapest. | . | . | . | . | . | . | nextGHM |
| 10. Nothing is built twice. | . | . | dupes.graph | . | . | . | checkupGHM, retireGHM |
| 11. Every token is rent. | . | . | . | trim.pointer | . | . | benchGHM, retireGHM |
| 12. What cannot be taken back is asked first. | . | . | mainpush.refuse, secrets.write | . | . | . | modelsGHM, retireGHM |
| 13. One folder, one writer. | layout.project | . | layout.project | . | . | . | . |
| 14. A loop is stopped, not watched. | . | . | breaker.trip, loop.cycle | breaker.trip, loop.cycle | . | . | . |
| 15. Every real mistake becomes a test. | . | . | . | . | . | . | benchGHM, checkupGHM |
| 16. Max's own words outrank the tools' rules; the newest correction wins. | . | . | . | . | . | . | heardGHM |
| 17. GithubMaster is judged from outside. | . | . | . | . | . | . | checkupGHM, surfaceGHM |

## Unenforced articles

- No piece at all: none.
- No piece by holder or citation (word likeness only, or nothing): 2 (61 by keyword).
- No piece at any live session moment (offline only, or nothing): 5, 6, 9.

## Over-policed articles (more than mean 34.5 + 1 sd 30.9 pieces)

- 10. Nothing is built twice.: 121 pieces (2 holder, 1 cited, 118 keyword)
- 13. One folder, one writer.: 75 pieces (1 holder, 0 cited, 74 keyword)

## Lawless pieces (235 of 494 match no article)

- bench (18): blocksGHM, contractdiffGHM, factorsGHM, fitGHM, fulluseGHM, itemsGHM, lineageGHM, liveGHM, oneLineGHM, personaGHM, price, receiptsGHM, repeatsGHM, speedGHM, splitGHM, touchGHM, verifyGHM, x22GHM
- check (21): acupuncturist.base, assay.order, chain.start, conflict.markers, coroner.base, doctor.base, dusk.dirty, dusk.rotate, gate.still, logs.append, nap.gap, nap.gitgc, nap.links, nap.lock, nap.outside, nap.stale, nap.timings, pharmacist.base, review.diff, somnologist.base, sweep.project
- guard (13): bigwrite.cap, envdump.refuse, guard.curlpipe, guard.fence, guard.forcepush, guard.grades, guard.rmroot, herdr.verbs, mainpush.githook, paidfuse.fuse, rebuild.notice, rules.base, secrets.githook
- kit (183): agent.lead, ansi.strip, breath.commit, budget.conductor, budget.deck, budget.forecast, budget.plan, budget.price, budget.spend, budget.startgate, budget.stop, budget.thermostat, budget.tide, budget.window, cache.blame, cache.churn, cache.clock, cache.depth, cache.freeze, cache.gap, cache.headless, cache.keep, cache.mcporder, cache.order, cache.pins, cache.proof, cache.rerun, cache.resetlog, capsule.date, caveman.gate, caveman.later, caveman.sub, chaos.env, compact.haiku, compact.indra, compact.lossdiff, compact.window, compact.young, coupling.git, decide.feedback, decide.log, decide.voice, deny.junk, entropy.zlib, firstlook.repo, fractal.obsidian, fractal.rules, goal.four, golden.snap, graphify.base+repos, graphify.route, gravity.fanin, guide.steps, guide.terms, guide.why, guide.whyline, handoff.census, handoff.redact, index.design, index.fence, index.finder, index.merge, index.seal, json.skeleton, keel.os, ledger.asof, ledger.drift, ledger.grades, ledger.refs, ledger.run, lift.budget, lift.delta, lift.dupes, lift.ledger, lift.mockcount, lift.numbers, lift.reach, lift.skips, lift.snapshot, lift.softgap, lift.tests, lift.todo, memory.graph, memory.recipes, meter.spark, mirror.agents, mutate.flip, obsidian.base, obsidian.base+dash, orphans.unref, owner.todo, packet.brief, packet.pair, packet.parity, packet.stale, page.cta, page.ship, page.stranger, plugins.lean, plugins.on, prompts.log, reads.budget, reads.deckx, reads.fence, reads.hash, reads.search, recall.absent, recall.antigen, recall.blindspot, recall.diffnote, recall.ledger, recall.pinned, recall.seen, recall.walk, recent.files, recipe.skill, rescue.reflog, route.bargain, route.cardpatch, route.delegid, route.dupspawn, route.helpcost, route.ladder, route.reader, route.retrylimit, route.returncap, route.stamp, route.stoploss, scope.onething, scope.path, skills.harness, sleep.brief, sleep.cards, sleep.preanswer, sleep.rent, spend.abort, spend.attrib, spend.burn, spend.halfway, spend.perturn, spend.subagent, spend.tags, spore.pack, start.layers, templates.base, tests.lastfail, tests.near, tests.syntax, timebox.minutes, tombstone.names, tools.cloudcut, tools.codemode, tools.mcpgate, tools.noskill, tools.price, trace.frames, trim.ansi, trim.blob, trim.chunkptr, trim.diff, trim.generated, trim.headtail, trim.install, trim.jsonkeys, trim.predict, trim.zipshare, twice.diff, undo.edit, watch.age, watch.authors, watch.ci, watch.design, watch.mood, watch.retro, watch.reverts, watch.rhythm, watch.selfmood, watch.silence, watch.swallowed, watch.timeline, watch.todos, wip.cap, words.coined

## Fingerprints (each article's own most distinctive words, stemmed)

- 0: constitution, tally, disappear, heardghm, unheld, law, promis, defin, broken, page  (title words: constitution)
- 1: claim, sent, fact, check, pass, dearest, back, creat, reply, touch  (title words: check, claim)
- 2: away, add, take, plan, taking, adds, side, shar, leav, effect  (title words: add, away, take)
- 3: prov, trust, pair, stack, land, together, alone, work, asked, workspace  (title words: prov, stack, trust)
- 4: answer, right, halv, loss, cheap, saving, arm, bare, wrong, winner  (title words: answer, cheap, loss, saving, wrong)
- 5: bet, change, roll, harmful, evidence, settl, risk, fix, effective, partly  (title words: bet, change, evidence, settl)
- 6: noise, signal, benjamini, hochberg, lucky, saving, judg, relabell, unstable, assum  (title words: noise, signal)
- 7: shap, fix, bet, learn, settlement, exam, test, question, work, list  (title words: fix, shap, test)
- 8: verdict, expir, stamp, evidence, page, table, mark, unstamp, refresh, become  (title words: chang, evidence, expir)
- 9: buys, cheapest, spend, know, worth, certain, hopeles, sheet, imagin, knowledge  (title words: bench, cheapest, know, spend)
- 10: built, twice, copy, future, second, share, split, fix, already, asked  (title words: built, twice)
- 11: rent, gets, token, odds, describe, shorten, guess, output, pays, button  (title words: rent, token)
- 12: taken, secret, button, push, cannot, asked, undone, master, layout, back  (title words: asked, back, cannot, first, taken)
- 13: writer, worktree, folder, overwrote, writ, merg, edit, instead, since, work  (title words: folder, writer)
- 14: stopp, loop, watch, circle, going, third, puts, time, round, byte  (title words: loop, stopp, watch)
- 15: mistake, real, incident, becom, replay, open, doctor, happen, typed, test  (title words: becom, mistake, real, test)
- 16: wins, correction, outrank, newest, rule, tool, word, holder, practice, safety  (title words: correction, newest, outrank, rule, tool, wins, word)
- 17: snapshot, outside, case, contract, judg, inside, advantage, blackbox, gordian, knot  (title words: judg, outside)

## Strongest placements per article (holder, then cited, then keyword score)

- 0: checkupGHM (holder), heardGHM (holder), law.edge (keyword), stampGHM (keyword), retireGHM (keyword)
- 1: checkupGHM (holder), claims.answers (holder), claims.files (holder), claims.tests (holder), panelGHM (keyword), protocol.style (keyword), claims.numbers (keyword), route.focus (keyword)
- 2: skills.shelf (keyword), budget.cap (keyword), soupGHM (keyword), index.count (keyword), index.chunk (keyword), sweep.hookfiles (keyword), briefs.base (keyword), index.trigram (keyword)
- 3: benchGHM (holder), checkupGHM (holder), sheetsGHM (keyword), guide.pc (keyword), retireGHM (keyword), caveman.emote (keyword), lift.spark (keyword), tests.flaky (keyword)
- 4: armsGHM (holder), nextGHM (holder), retireGHM (cited), yieldGHM (keyword), panelGHM (keyword), soupGHM (keyword), benchGHM (keyword), run.lean (keyword)
- 5: evolveGHM (holder), retireGHM (cited), forecastGHM (keyword)
- 6: benchGHM (holder), evolveGHM (holder), nextGHM (keyword), creditGHM (keyword), retireGHM (keyword), triGHM (keyword)
- 7: evolveGHM (holder), nextGHM (keyword), panelGHM (keyword), guide.learn (keyword), benchGHM (keyword), caveman.emote (keyword), route.focus (keyword), run.fixtests (keyword)
- 8: benchGHM (holder), nextGHM (holder), stampGHM (holder), retireGHM (cited), evolveGHM (keyword), panelGHM (keyword), trim.quiet (keyword), recall.focus (keyword)
- 9: nextGHM (holder), panelGHM (keyword), benchGHM (keyword), yieldGHM (keyword)
- 10: checkupGHM (holder), dupes.graph (holder), retireGHM (cited), index.synapse (keyword), memory.changelog (keyword), panelGHM (keyword), recall.focus (keyword), route.nerve (keyword)
- 11: benchGHM (holder), retireGHM (holder), trim.pointer (holder), creditGHM (keyword), readmeGHM (keyword), trim.shellonce (keyword), budget.fresh (keyword), triGHM (keyword)
- 12: mainpush.refuse (holder), secrets.write (holder), modelsGHM (cited), retireGHM (cited), panelGHM (keyword), benchGHM (keyword), deny.base (keyword), tools.connectors (keyword)
- 13: layout.project (holder), index.synapse (keyword), route.focus (keyword), memory.changelog (keyword), bus.base (keyword), ledger.record (keyword), docs.commands (keyword), benchGHM (keyword)
- 14: breaker.trip (holder), loop.cycle (holder), panelGHM (keyword), cache.handoff (keyword), route.focus (keyword), shutdown.stub (keyword), breath.ship (keyword), protocol.style (keyword)
- 15: benchGHM (holder), checkupGHM (holder), minerGHM (keyword), antigram.base (keyword), panelGHM (keyword), budget.count (keyword), cache.lint (keyword), compact.base (keyword)
- 16: heardGHM (holder), protocol.style (keyword), briefs.style (keyword), memory.fractal (keyword), benchGHM (keyword), route.focus (keyword), caveman.style (keyword), caveman.emote (keyword)
- 17: checkupGHM (holder), surfaceGHM (holder), benchGHM (keyword), guard.running (keyword), route.reflex (keyword)

## Sensitivity: the one free choice (how much a word common to many pieces is discounted)

| damping | lawless | pieces per article 0..17 |
|---|---|---|
| full | 283 | 5 45 41 56 31 2 5 19 7 2 102 11 20 24 15 11 5 3 |
| sqrt (default) | 235 | 5 60 61 60 46 3 6 36 17 4 121 21 45 75 26 19 11 5 |
| none | 50 | 5 98 94 147 84 10 11 45 60 6 163 184 168 327 45 66 57 27 |
