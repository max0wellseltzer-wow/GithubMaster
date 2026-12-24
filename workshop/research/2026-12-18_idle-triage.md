# Idle pieces triage, 2026-12-18: every unused, unmeasured piece tried once

What: `retireGHM idle` listed 101 pieces. A fix the same day (a piece with no `Measured:` line counts as unmeasured too)
raised the count to 198 of 543. Thirteen helpers each took one family. For every piece they ran its selftest, installed it
into a scratch repo, drove it with real-looking hook events or real GHM files, and looked for a twin.
Limits: each piece got one try, with no live session and no bench rows. These verdicts are judgement, not measurement.
Deleting a piece is Max's word, given line by line (config/renames.txt).

Selftests: **198 of 198 pass.** Every verdict below is about value, not about whether the piece runs.

## Tally

| verdict | count | meaning |
|---|---|---|
| KEEP | 65 | works and fills a gap: wired into a named stack, still "Measured: not measured" until a bench row |
| FOLD | 84 | its one unique bit carried into a named piece; the folder can then go |
| RETIRE | 48 | duplicate, inert (no input exists), noise, or unproven with a per-call cost |
| UNDECIDED | 1 | sleep.rent: needs a night run with config/ledger.md |

## Bugs found while using them

- **lift.snapshot**: install.py refuses on a `kits/kits` path and leaves snap.py half-installed.
- **recall.testcopy**: install does not copy its dependency pack.py (ModuleNotFoundError once installed).
- **lift.nodes**: the word "test" matches any gap, so nothing is ever UNTESTED.
- **trim.rows**: a shared path prefix (`/home/user/`) folds a whole `find` listing into one row.
- **index.stem**: "running" becomes "runn". **index.rank**: traceback on a file with a syntax error.
- **spend.receipt**: turns=1 for a 600-line session. **spend.myth**: 0 bytes counted on a skill call. Budget pieces copy bill.py but not prices.json.
- **compact.numbers**: flags `parser.py` as lost when the summary says `src/parser.py`.
- **assay.count**: false positives on unittest `assertEqual` and `mock.assert_called_once`.
- **guard.running**: blocks `kill -0` (a liveness probe).
- Several install.py files refuse `--selftest` although their docstring points there: proof.fatigue, proof.gate, receipts.census,
  receipts.recall, and 11 spend/trim pieces.
- **Route Task hooks**: preamble, readonce, rolecard and cwdpin all rewrite the prompt via updatedInput. Installed together,
  the last writer probably wins. This is untested.

## Real findings in GHM itself

- cache.pins: `README.md:223` says "until 2026-12-12" (expired).
- recall.dupe: two "judge claims before shipping" failure notes (2026-12-14 / 12-18) are 0.68 near-duplicates.
- cache.hookbytes: PostToolUse:Bash adds 27 KB across 14 transcripts, all of it changing bytes. SubagentStart:apex-reader adds 15 KB.
- trim.zipshare: 67% of Bash outputs and 92% of Agent outputs in recent transcripts repeat.

## KEEP (65)

- Guards: guard.forcepush, guard.rmroot (safe); guard.running (marathon); guard.sentinel (on-demand bench check)
- Checks: assay.flip, assay.order, claims.confess, claims.trace, dusk.dirty, dusk.rotate, nap.links, nap.outside, nap.timings
- Find: index.fuzzy (absorbs prefix), reads.budget, reads.hash, recall.symbolcheck, recall.antigen, recall.blindspot, recall.cited,
  recall.diffnote, recall.dupe, recall.pinned, route.dupspawn, route.pastecap, route.retrylimit, route.returncap, route.stamp, route.stoploss
- Limit: cache.hookbytes, cache.mcporder, cache.pins, cache.resume, cache.stub, deny.junk, deny.widesearch, run.hint, agent.lead,
  tools.mcpgate, tools.price, spend.abort, spend.subagent (absorbs spend.reads)
- Shrink: trim.headtail (pytest -v 24.9 KB -> 2.7 KB, failure kept), trim.jsonkeys (35.7 MB graph.json -> 1.8 KB), trim.ansi (3.9 KB -> 0.9 KB),
  trim.retry, trim.generated, trim.zipshare
- Remember: compact.lossdiff, handoff.census, handoff.redact, packet.scar, packet.stale, spore.pack
- Test: lab.panel, ledger.tolerance, lift.bisect, lift.budget, lift.dupes, lift.skips, lift.snapshot, lift.ledger, lift.mockcount, lift.reach, proof.gate

## FOLD (84): carry the unique bit, then the folder can go

| folded piece | into |
|---|---|
| loadout/checks/assay/assay.slow | tests.prefetch |
| loadout/checks/assay/assay.count | lift.tests |
| loadout/checks/claims/claims.ahead | claims.tests |
| loadout/checks/claims/claims.carry | ledger.cite |
| loadout/checks/claims/claims.lineage | ledger.cite |
| loadout/checks/rerun/rerun.pair | tests.flaky |
| loadout/kits/test/flaky/flaky.vote | tests.flaky |
| loadout/checks/dusk/dusk.branch | dusk.dirty |
| loadout/checks/dusk/dusk.fingerprint | dusk.dirty |
| loadout/checks/dusk/dusk.weight | budget.startgate |
| loadout/kits/find/index/index.bm25 | index.words |
| loadout/kits/find/index/index.prefix | index.fuzzy |
| loadout/kits/find/index/index.shard | index.trigram |
| loadout/kits/find/index/index.stale | index.changed |
| loadout/kits/find/index/index.delta | index.changed |
| loadout/kits/find/index/index.alias | index.finder |
| loadout/kits/find/index/index.inverted | index.sections |
| loadout/kits/find/index/index.lookup | trim.search |
| loadout/kits/find/index/index.rank | index.defs |
| loadout/kits/find/index/index.size | index.count |
| loadout/kits/find/index/index.stem | index.words |
| loadout/kits/find/index/index.tombstone | index.cold |
| loadout/kits/find/reads/reads.since | reads.once |
| loadout/kits/find/reads/reads.samefile | reads.once |
| loadout/kits/find/reads/reads.limit | reads.fence |
| loadout/kits/find/reads/reads.logtail | reads.fence |
| loadout/kits/find/recall/recall.budgetcut | recall.pack |
| loadout/kits/find/recall/recall.palimpsest | memory.changelog |
| loadout/kits/find/recall/recall.contradict | recall.dupe |
| loadout/kits/find/recall/recall.firstturn | recall.situate |
| loadout/kits/find/recall/recall.orphan | recall.edges |
| loadout/kits/find/recall/recall.stale | recall.edges |
| loadout/kits/find/recall/recall.recency | recall.cited |
| loadout/kits/find/recall/recall.testcopy | index.sections |
| loadout/kits/find/route/route.briefsize | route.pastecap |
| loadout/kits/find/route/route.cwdpin | route.pastecap |
| loadout/kits/find/route/route.echo | route.returncap |
| loadout/kits/find/route/route.fanout | route.pool |
| loadout/kits/find/route/route.handoff | route.stamp |
| loadout/kits/find/route/route.resumepin | route.stamp |
| loadout/kits/find/route/route.readonce | route.reader |
| loadout/kits/find/route/route.tierbook | route.ladder |
| loadout/kits/find/route/route.twophase | route.card |
| loadout/kits/limit/cache/cache.fence | cache.startfile |
| loadout/kits/limit/cache/cache.knee | cache.proof |
| loadout/kits/limit/deny/deny.priced | tools.unused |
| loadout/kits/limit/skills/skills.librarian | skills.base |
| loadout/kits/limit/tools/tools.concise | trim.pointer |
| loadout/kits/limit/spend/spend.cachehit | budget.bill |
| loadout/kits/limit/spend/spend.rates | budget.bill |
| loadout/kits/limit/spend/spend.receipt | budget.bill |
| loadout/kits/watch/meter/meter.outputs | budget.bill |
| loadout/kits/limit/spend/spend.myth | budget.count |
| loadout/kits/limit/spend/spend.reads | spend.subagent |
| loadout/kits/limit/spend/spend.split | budget.cap |
| loadout/kits/shrink/trim/trim.agebin | trim.same |
| loadout/kits/shrink/trim/trim.noisefloor | trim.quiet |
| loadout/kits/shrink/trim/trim.rows | trim.headtail |
| loadout/kits/shrink/trim/trim.tree | trim.paths |
| loadout/kits/remember/compact/compact.budget | compact.base |
| loadout/kits/remember/compact/compact.names | compact.base |
| loadout/kits/remember/compact/compact.rulings | compact.base |
| loadout/kits/remember/compact/compact.numbers | compact.lossdiff |
| loadout/kits/remember/dawn/dawn.age | layout.project |
| loadout/kits/remember/drift/drift.carry | ledger.drift |
| loadout/kits/remember/handoff/handoff.ask | packet.state |
| loadout/kits/remember/handoff/handoff.size | packet.brief |
| loadout/kits/remember/packet/packet.expiry | packet.state |
| loadout/kits/remember/packet/packet.merge | packet.parity |
| loadout/kits/test/lab/lab.deltacheck | lab.codebook |
| loadout/kits/test/ledger/ledger.actuary | ledger.tries |
| loadout/kits/test/ledger/ledger.payoff | ledger.books |
| loadout/kits/test/ledger/ledger.refusal | ledger.drift |
| loadout/kits/test/lift/lift.nodes | lift.softgap |
| loadout/kits/test/lift/lift.stale | ledger.drift |
| loadout/kits/test/proof/proof.fatigue | proof.gate |
| loadout/kits/test/proof/proof.inverse | mutate.flip |
| loadout/kits/test/proof/proof.red | tests.lastfail |
| loadout/kits/test/proof/proof.regulator | packet.pair |
| loadout/kits/test/receipts/receipts.census | ledger.record |
| loadout/kits/test/receipts/receipts.recall | recall.ledger |
| loadout/kits/test/bins/bins.five | lift.triage |
| loadout/kits/test/falsify/falsify.chain | lift.decider |
| loadout/kits/test/falsify/falsify.cheap | lift.reach |

## RETIRE (48): the exact lines for config/renames.txt, waiting on Max's yes

```
loadout/checks/claims/claims.label -> (deleted)
loadout/checks/claims/claims.never -> (deleted)
loadout/checks/dusk/dusk.exitkind -> (deleted)
loadout/checks/dusk/dusk.leaks -> (deleted)
loadout/checks/dusk/dusk.promises -> (deleted)
loadout/checks/nap/nap.blur -> (deleted)
loadout/checks/nap/nap.gitgc -> (deleted)
loadout/checks/nap/nap.hotlist -> (deleted)
loadout/checks/nap/nap.slice -> (deleted)
loadout/checks/nap/nap.stale -> (deleted)
loadout/kits/find/index/index.bits -> (deleted)
loadout/kits/find/index/index.ring -> (deleted)
loadout/kits/find/index/index.cascade -> (deleted)
loadout/kits/find/index/index.minhash -> (deleted)
loadout/kits/find/index/index.vocab -> (deleted)
loadout/kits/find/recall/recall.leitner -> (deleted)
loadout/kits/find/recall/recall.aftershock -> (deleted)
loadout/kits/find/recall/recall.expiry -> (deleted)
loadout/kits/find/recall/recall.halflife -> (deleted)
loadout/kits/find/recall/recall.pathcheck -> (deleted)
loadout/kits/find/route/route.cheapfirst -> (deleted)
loadout/kits/find/route/route.preamble -> (deleted)
loadout/kits/find/route/route.rolecard -> (deleted)
loadout/kits/find/route/route.scopefence -> (deleted)
loadout/kits/find/route/route.survival -> (deleted)
loadout/kits/limit/cache/cache.paths -> (deleted)
loadout/kits/limit/cache/cache.siblings -> (deleted)
loadout/kits/limit/cache/cache.twins -> (deleted)
loadout/kits/limit/cache/cache.unused -> (deleted)
loadout/kits/limit/tools/tools.subset -> (deleted)
loadout/kits/limit/spend/spend.admit -> (deleted)
loadout/kits/limit/spend/spend.bank -> (deleted)
loadout/kits/limit/spend/spend.refund -> (deleted)
loadout/kits/watch/meter/meter.drift -> (deleted)
loadout/kits/shrink/trim/trim.bloom -> (deleted)
loadout/kits/remember/compact/compact.echo -> (deleted)
loadout/kits/remember/compact/compact.flip -> (deleted)
loadout/kits/remember/dawn/dawn.verify -> (deleted)
loadout/kits/remember/handoff/handoff.clock -> (deleted)
loadout/kits/remember/handoff/handoff.hash -> (deleted)
loadout/kits/remember/handoff/handoff.pins -> (deleted)
loadout/kits/remember/packet/packet.order -> (deleted)
loadout/kits/test/lab/lab.cagewright -> (deleted)
loadout/kits/test/lab/lab.evo -> (deleted)
loadout/kits/test/lab/lab.sutrafilter -> (deleted)
loadout/kits/test/proof/proof.assay -> (deleted)
loadout/kits/test/receipts/receipts.pair -> (deleted)
loadout/kits/test/lab/lab.glyph -> (deleted)
```

Why, in short: claims.label (twin of claims.numbers), claims.never (crude), dusk.exitkind/leaks/promises (write files nothing reads; wrong for dusk.promises, whose start hook read its file: back since 2026-12-24),
nap.blur/hotlist/slice (no consumer or no input), nap.gitgc (git does it), nap.stale (git log), index.bits (9 s), index.ring/minhash/vocab
(no caller), index.cascade (= git grep, slower), recall.leitner (hook on every call), recall.aftershock/expiry/halflife (no input exists),
recall.pathcheck (56 flags, 0 real), route.cheapfirst/rolecard (inert without hand tables), route.preamble (placeholder text),
route.scopefence (never fired), route.survival (prints nothing), cache.paths/siblings/twins/unused and tools.subset (zero or false hits here),
spend.admit/bank/refund (no decision attached), meter.drift (nothing writes forecast.log), trim.bloom (never fired), compact.echo (compact.base
returns owner words whole), compact.flip (no "decision:" lines exist), dawn.verify (twin of handoff.census, unbounded), handoff.clock/hash/pins
(manual, git covers it), packet.order (misses real references), lab.cagewright/evo/sutrafilter/glyph (no card uses them), proof.assay
(manual, samples 3), receipts.pair (false positives on normal packets).

## Outcome (same day, Max: "yes to both")

- **All 84 folds carried**, each with a selftest case in its target, then the folder deleted. The 7 a first worker skipped were
  re-aimed where the bit fits: assay.slow -> lift.reach (writes the durations it reads), claims.ahead -> claims.tests (already
  covered; docstring only), index.bm25 + index.stem -> index.sections (`--rank`), reads.limit + reads.logtail -> reads.budget,
  spend.split -> spend.abort (`probe` option); recall.orphan + recall.stale -> recall.dupe (`--links`).
- **48 retired.** config/renames.txt holds all 132 delete lines under Max's word.
- **Every keep is in a stack**, plus the 17 fold targets that turned idle when the only piece naming them went. New stacks:
  `helpers` (subagent hooks) and `readers` (whole-read guards). Every touched stack holds on the bench (STACKS.md).
- **Kept from going idle again:** checkupGHM prints `WARN N idle pieces` with their names at every run. After this: 0 of 411.
- Bugs in the list above: fixed, each with a selftest case. Exceptions: guard.running's kill -0 and lift.snapshot's install
  were written with their test; several folds were not run red first (workers said so).
- Not done: no piece here is measured yet ("Measured: not measured"). The next step is bench rows for the strongest
  keeps (trim.headtail, trim.jsonkeys, guard.forcepush, guard.rmroot, reads.budget, route.pastecap, handoff.redact).
