# Cross-pollination of the brain map: skills and protocols bred onto each part (experimental, 2026-11-05)

Asked by Max (cloud session 2827cff6): "use crosspollination /skills and protocols on different parts of the brain file".
The brain file is the map in `brain/CLAUDE.md`. Each line of the map names a part; this note takes every part as one
parent, crosses it with one library skill and one protocol attribute, and names the offspring. Method: `cross-breed`
(operator table) and `pollinator-routing` (which pairs are different jobs yet connected). Protocol attributes are the
twelve from `ideas/2026-10-27_slop-protocols-for-the-brain.md`, numbered the same way (P1 to P12).

This is SELECTION, not result. Nothing here is built or adopted. Every grade is one reading, by me, not a test.
No new rule is proposed; anything that would become a rule is marked "Max's call". The originals in `C:\SLOPOG` stay
unedited and uncopied. A child is kept only on hybrid vigor (it does something neither parent does alone); a child that
is one parent lightly edited is STERILE and dropped; one thinner than both is DEPRESSION and dropped.

Receipts: `skill-library/cross-breed/breed_plan.py --selftest` 3 PASS lines printed; `skill_soup.py` run over the
part names (context lineage ideas sleep handoffs library hotspots archive) gave 28 named candidates, used for the
operators below; `pollinator-routing/pollinate.py --only <26 brain-fit skills>` ranked finish-everything x
promise-ledger (1.28), merkle-tree x ratchet (0.99), module-rent x ratchet (0.98), lineage-ledger x
transcript-miner (0.98) as the most connectable different-job pairs. `protocol-kit/scripts/pk.py selftest` passed.
Nothing else ran.

## The crosses, one per part of the map

| # | Part of the map | Skill parent (what is taken) | Protocol parent | Operator | Offspring | Vigor | Grade |
|---|---|---|---|---|---|---|---|
| 1 | `CONTEXT.md` (now and next) | `detector-not-the-drift` (count META turns against the tag log) | P10 object:meta floor | graft: a drift anchor on the context file as rootstock | **context-anchor**: Max's latest ask sits verbatim on the first line of CONTEXT.md; `pk.py tag` writes OBJECT/META per brain commit; pulse prints the ratio. Candidate 2 of the 10-27 note, now with its tool named | beats both: the protocol has no file, the skill has no anchor text | KEEP |
| 2 | `CONTEXT.md` (the dated log) | `sediment` (depth is age; find unconformities) | P4 append-only history | conjugation: one capability passed in | **context-gaps**: read the dated lines as layers and print the date gaps longer than N days, so a silent stretch is visible | modest: new reading of an existing file | DEFER (cheap; after 1) |
| 3 | `_decisions.md` | `cross-cutting-check` (a row may cite only rows above it) | P3 seals with reopen conditions | reassortment: swap the cite-check module from DECISIONS.md onto the brain's own list and `_sleep/settled.tsv` | **settled-crosscut**: every settled id and reopen condition is cited by something live, or flagged PHANTOM | the skill already runs on DECISIONS.md; the brain list is 1 line today, so the child has nothing to catch yet | DROP for now (sterile at this size) |
| 4 | `_lineage.md` | `lineage-ledger` (birth record: parents, operator, Max's prompt) | P11 provenance | symbiogenesis: lineage absorbs the ledger's record shape | **lineage-method-tag**: each lineage line names its method (bud, cross, clone, compost) and parents in a fixed field, so `_lineage.md` becomes parseable. Candidate 6 of the 10-27 note | the ledger has the shape, the file has the history; neither alone is both | KEEP |
| 5 | `_lineage.md` x `ideas/` | `transcript-miner` (what Max really said) x `prompt-genealogy` | P11 provenance | pollination: pollinator-routing's 0.98 pair | **lineage-reverse-check**: for each ideas/ file, is there a lineage line; for each lineage line, does its child path exist | a census, not a rule; finds orphans both ways | KEEP |
| 6 | `ideas/` (unused ideas) | `leitner-recheck` (re-verify on 1,2,4,8 schedule) | P9 re-verification | crossover: RIPE at 14 days (how-ideas-reproduce) spliced with the Leitner box | **ripe-leitner**: a seed not acted on when RIPE is re-shown after 1, 2, 4, 8 sleeps, then marked DORMANT. Candidate 5 of the 10-27 note, moved from STILL files to seeds | adds forgetting, which RIPE lacks | KEEP |
| 7 | `ideas/` | `stigmergy` (use deposits, evaporation decays) | P2 rent | heterosis: fuse read counts (sleep `--replay`) with decay | **idea-pheromone**: ideas rank by reads minus decay; pulse shows the top 3 and bottom 3 | overlaps sleep's rent and DORMANT; not clearly better than both | DEFER |
| 8 | `savings/` (token lessons) | `module-rent` (catches per period) | P2 rent | conjugation | **saving-rent**: each saving note names the measurement that would show it still saves; sleep lists notes with no receipt in 30 days | both notes already carry numbers; the child only asks for the re-measure | DEFER (small) |
| 9 | `library/` (catalog, texts) | `minhash` (near-duplicates) | P6 census | pollination: the sleep near-dup pass broadcast onto catalog.jsonl | **catalog-dedupe-census**: count near-duplicate titles across sources (OpenAlex, Open Library, Archive, Gutenberg) and report, never delete | the library has no duplicate count today | KEEP |
| 10 | `library/research-2026-11-02/APPLY.md` | `card-truth-check` (every cite must still stand) | P9 re-verification | graft | **apply-truth**: each "applied" line in APPLY.md is checked against today's code by its path cite | the skill exists; the file is just another cite list, so this is near-sterile | DEFER (run the skill as is) |
| 11 | `hotspots.py` | `immune-memory` (remembered antigens) | P8 antibodies | symbiogenesis: hotspots absorbs a memory of past tops | **hotspot-memory**: a file that leaves the top 10 and returns is flagged RECURRING; a new entrant is NEW | hotspots prints a snapshot with no memory; the skill has memory with no churn data | KEEP |
| 12 | `hotspots.py` | `homeostasis` (hold a value) | P12 size budgets | mutation | a controller that steers work toward hot files | a report should not steer work; that is Max's call, and the protocol says the detector must not become the drift | DROP |
| 13 | `handoffs/` | `handoff-board` (age, first next step, superseded) x `promise-ledger` | P8 closure gate | heterosis: pollinator-routing's top pair (finish-everything x promise-ledger, 1.28) | **handoff-promises**: each handoff's "next" lines are graded KEPT or OPEN against the later handoffs and commits; the board shows the open count. Candidate 4 of the 10-27 note made a report, never a block | board has age, ledger has grading; the child has both | KEEP |
| 14 | `handoffs/` | `write-ahead-log` (append, CRC, replay stops at a torn tail) | P5 stamped hashes | graft | **handoff-wal**: each handoff written gets a sha12 line in an append-only index | sleep already stamps a Merkle root over everything it reads; this duplicates it | DROP (sterile) |
| 15 | `_me/` (the regenerated copies) | `merkle-tree` x `ratchet` (pollinator-routing 0.99) | P5 stamped hashes, P1 memory is files | reassortment | **me-drift-check**: pulse compares each `_me/` copy's hash to its live source and prints STALE per file; ratchet refuses a copy older than the one it replaces | sources.txt already marks COPY = LIVE for sleep; the per-file STALE line in pulse is the new part | DEFER (check sleep's existing COPY = LIVE output first) |
| 16 | `_archive/` (never deleted) | `union-find` (group copies) | P6 census | conjugation | **archive-families**: group the dated global-CLAUDE.md and max-buttons.zip copies into families and print the count per family and the span of dates | an inventory the folder lacks; read-only | KEEP (small) |
| 17 | `_archive/` | `apoptosis` (retire after sustained ill-health) | P2 rent | mutation | retire unread archive items | the charter says never deleted | DROP (violates the parent) |
| 18 | `_sleep/`, `sleep.ps1` | `retire-a-rule` x `rule-edit-gate` | P3 seals | reassortment | **settled-guard**: sleep refuses to list an item in REVIEW whose settled reopen condition is unmet | sleep already consults settled.tsv (10-27 note: "Seals (3)") | DROP (sterile) |
| 19 | `sleep.ps1` | `protocol-kit` `pk.py grade` (weakest input wins) | P9 re-verification | graft | **review-grades**: each REVIEW item carries S1/S2/S3 from pk.py so Max sees which findings are counts and which are guesses | REVIEW lines carry file:line but no grade; the kit has grades but no REVIEW | KEEP |
| 20 | `pulse.ps1` | `finish-everything` (every ask has evidence) | P8 closure gate | pollination | **pulse-open-asks**: pulse prints the count of OPEN lines from 13 and the oldest one | depends on 13 | DEFER (after 13) |
| 21 | `snapshot.ps1` | `cross-cutting-check` | P4 append-only | conjugation | **snapshot-order**: after a snapshot, check that `_lineage.md` and `_decisions.md` are still newest-on-top with no out-of-order dates | tiny; catches a hand-merge mistake the AGENTS.md rule warns about | KEEP (small) |
| 22 | `_drills/` | `peer-handoff` (a fresh reader does the task) | P9 re-verification, fire drill (order 53) | leitner crossover | **drill-leitner**: drill 3 is due when the last PARTLY ENOUGH is older than 2x the gap between drills 1 and 2; pulse says DRILL DUE | drills 1 and 2 are both 10-27 and nothing schedules a third | KEEP |

## Pollination (one trait broadcast across every part)

- **P11 provenance everywhere**: every file the brain writes (REVIEW, handoff, idea, savings note) carries on its first
  line the method and parents that made it, the way this note and the 10-27 note do. Grade: KEEP as a habit, not a rule
  (a rule needs Max).
- **P6 census before judging**: every candidate above that counts something (2, 5, 9, 11, 16, 21, 22) prints counts
  and never changes a file. Grade: KEEP; it is already how sleep and pulse work.
- **P10 the detector must not become the drift**: this note is META work. One check for Max: how many brain commits
  since 2026-11-01 touched only the brain. Not computed here (would be a number from a count I did not run).

## Tally

22 one-to-one crosses: KEEP 11 (1, 4, 5, 6, 9, 11, 13, 16, 19, 21, 22), DEFER 6 (2, 7, 8, 10, 15, 20), DROP 5 (3, 12,
14, 17, 18), plus the provenance habit, kept but not one of the 22. Some KEEPs revive candidates 2, 4, 5, 6 of the 10-27
note with a tool now named.
(Corrected 2026-11-06 at merge: the line said "KEEP 12", which made the tally 23 for 22 crosses, and "Three of the
KEEPs revive candidates 2, 4, 5, 6", four candidates for three KEEPs; which KEEP revives which is not in this note.) The cheapest first build, if Max wants one: 21 (snapshot-order), then 16, then 22, then 13.

## Max's calls

- Whether any KEEP buds (each would be a `brain/` script or a pulse line, with a receipt, and a `_lineage.md` line).
- 1 (context-anchor) and 13 (handoff-promises) change what pulse prints every session start; that is close to a rule.
- Whether the twelve protocol attributes should be numbered P1 to P12 in future brain notes, as here.
