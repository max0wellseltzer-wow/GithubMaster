# Consolidating memory in the brain: a brainstorm (experimental, 2026-10-27)

Asked by Max: look at our skills (archived ones too), our own protocols, computer science and at least 40 coding and
design books, and brainstorm ways to consolidate memory in the brain. Nothing here is built or adopted yet. Each idea
is a seed that can bud, cross, be cloned or be composted (`2026-10-27_how-ideas-reproduce.md`).

## What memory there is today (counted 2026-10-27)
- Global CLAUDE.md (the main memory), DECISIONS.md, project CLAUDE.md files, and the plans/RESTART_*.md handoffs.
- `~/.claude/memory-archive-2026-10-24`: 158 files from when auto-memory was switched off. `~/.claude/transcript-archive`.
- 14 retired skills in `~/.claude/skills_archive` (some appear in several waves). Examples: seed-bank, interrupted-truth, murmuration, daisyworld.
- `living_prompts/` LP-001..004, `brain/` (snapshot, pulse, lineage).
Consolidating means fewer places to look, with no fact lost.

## The big idea: sleep (systems consolidation)
In people, the hippocampus takes in the day fast, and in sleep it replays the day into the cortex, where knowledge
lasts. Here, the transcripts and the session's notes are the hippocampus, and the brain is the cortex.
A **sleep pass** at a session's end (or nightly) would:
1. **Replay**: read the session's prompts and outcomes (session-ledger, transcript-miner, dream-recombination).
2. **Keep what recurs**: a fact said in 2 or more sessions is promoted. Anything said once stays in the transcript
   archive (spaced repetition; a Leitner box, as leitner-recheck already uses).
3. **Merge near-duplicates**: minhash or simhash find the same fact in several files, and one file becomes the home
   of each fact.
4. **Forget on purpose**: stigmergy, where each use strengthens a note and an unused note fades; memory-prune drafts
   a forget list for Max. Nothing is deleted; it goes to `_archive/`.

## Fourteen ways to consolidate (source of each in brackets)
1. **One fact, one home, pointers elsewhere.** The Single Source of Truth / DRY principle [The Pragmatic Programmer].
   The brain's map already "holds nothing, only points". Extend that to every memory file.
2. **Content-addressed memory.** Store each note by its sha256, so a copy of the same note is stored once and every
   reference stays valid after a move [content-store skill; Git's object model, *Pro Git*].
3. **One Merkle root for the whole memory.** The pulse prints a single fingerprint: if it is the same as yesterday's,
   nothing has changed anywhere [merkle-tree skill].
4. **Write-ahead log, then compact.** Every new memory is first appended to one log, and the sleep pass compacts it
   into the files: an LSM tree [*Designing Data-Intensive Applications*; write-ahead-log skill].
5. **Layers by age.** New on top and old below, with gaps in time flagged [sediment skill]. The `_archive/` names
   with a date and time already work this way.
6. **Event sourcing.** The `_decisions.md` and `_lineage.md` logs are the truth; CONTEXT.md is a view rebuilt from
   them [*Domain-Driven Design*; *Implementing DDD*].
7. **The bounded-context map.** One line per memory place saying what it owns, so no two files own the same fact
   [*Domain-Driven Design*; Conway's law].
8. **The cache hierarchy.** L1 is the global CLAUDE.md (loaded every turn, kept tiny). L2 is the brain map (read when
   needed). L3 is the archive (searched, never loaded). Promote and demote between levels by use [*Computer Systems:
   A Programmer's Perspective*; lru-cache skill].
9. **Zettelkasten cards.** Each atomic idea is one file with links to the others. Consolidating means linking, not
   merging [*How to Take Smart Notes*, Ahrens; concept-card skill].
10. **Progressive summarization.** Each layer is shorter and bolder than the one below it: transcript, then session
    note, then brain line, then CLAUDE.md rule [*Building a Second Brain*, Forte; the blank folder came from that
    tradition].
11. **Immune memory for mistakes.** Each scar (a bug that bit) becomes an antibody, so a repeat is recognized at
    once [immune-memory skill; lace-cycle scars.md; scar-to-rule].
12. **Retire gracefully.** A note that fails its truth check three times in a row is retired, and a single blip is
    tolerated [apoptosis skill; skill-retire's archive-move-repoint order].
13. **The seed bank.** Revive the archived skills' best ideas as seeds: seed-bank ("didn't we have a skill for X?"),
    interrupted-truth (check the disk after an interrupt), murmuration (sessions agreeing by local averaging, which
    fits the #41 mailbox).
14. **Homeostasis on size.** A PI controller keeps L1 (CLAUDE.md) near a target size. When it grows, the sleep pass
    moves the oldest lines down to the brain [homeostasis skill; *Thinking in Systems*, Meadows].

## The 40+ books behind these ideas (one lesson each)
Code and craft:
1. *Structure and Interpretation of Computer Programs*: name an abstraction once, then build on it.
2. *The Pragmatic Programmer*: DRY, one home per fact.
3. *Clean Code*: one thing per unit, so one fact per note.
4. *Refactoring* (Fowler): change the structure in small steps that keep behaviour, so move notes one at a time.
5. *Working Effectively with Legacy Code*: put a check around the old memory before moving it.
6. *A Philosophy of Software Design* (Ousterhout): deep modules, small interfaces; the map is the interface.
7. *Code Complete*: manage complexity first.
8. *The Mythical Man-Month*: conceptual integrity; one mind shapes the structure (Max's charter).
9. *Programming Pearls*: back-of-envelope sizes first, so count the files before planning.
10. *The Art of Computer Programming*: pick the data structure, and the algorithm follows.
11. *Introduction to Algorithms* (CLRS): union-find to merge duplicate notes into one.
12. *Algorithms* (Sedgewick): tries and search for fast lookup by prefix.
13. *Designing Data-Intensive Applications*: logs, compaction, derived views.
14. *Database Internals*: B-trees vs LSM; write fast now, organize later.
15. *Computer Systems: A Programmer's Perspective*: the memory hierarchy.
16. *Operating Systems: Three Easy Pieces*: paging, so load a page of memory only when it is touched.
17. *Pro Git*: content addressing and immutable history.
18. *Domain-Driven Design* (Evans): bounded contexts and a shared language (max-lexicon).
19. *Release It!*: bulkheads, so one broken memory file cannot spoil the rest.
20. *Site Reliability Engineering*: toil budgets, so automate the sleep pass, don't hand-tend it.
21. *Accelerate*: small batches, fast feedback.
22. *Test-Driven Development by Example*: a red check before a change, so prove a fact is lost before calling it lost.
23. *Growing Object-Oriented Software, Guided by Tests*: walking skeleton; build the thinnest sleep pass first.
24. *Domain Modeling Made Functional*: make illegal states unrepresentable, e.g. a note without a source is refused.
25. *Out of the Tar Pit*: state is the main source of complexity; derive views, store facts.
26. *Gödel, Escher, Bach*: strange loops; the brain describing the brain.
Design and thinking:
27. *The Design of Everyday Things* (Norman): knowledge in the world vs in the head; put memory where it is needed.
28. *Don't Make Me Think* (Krug): the map must be obvious at a glance.
29. *A Pattern Language* (Alexander): patterns that combine and grow, a living structure.
30. *The Nature of Order* (Alexander): structure-preserving transformations; grow without breaking what works.
31. *Notes on the Synthesis of Form*: split the problem where the forces are weakest.
32. *How Buildings Learn* (Brand): shearing layers; fast layers (CONTEXT) on top of slow ones (charter).
33. *Thinking in Systems* (Meadows): stocks, flows and feedback loops.
34. *The Sciences of the Artificial* (Simon): near-decomposable hierarchies.
35. *Envisioning Information* / *The Visual Display of Quantitative Information* (Tufte): small multiples; the pulse as a sparkline.
36. *Information Architecture* (Rosenfeld, Morville): organization, labelling, navigation and search systems.
37. *Seeing Like a State* (Scott): don't over-tidy a living system; local knowledge (mētis) is lost.
38. *How to Take Smart Notes* (Ahrens): atomic, linked notes.
39. *Building a Second Brain* (Forte): CODE (capture, organize, distill, express) and progressive summarization.
40. *Make It Stick*: retrieval practice; a memory that is never retrieved fades.
41. *The Organized Mind* (Levitin): offload to the outside world, then trust the system.
42. *Antifragile* (Taleb): small stresses (the pulse's checks) make the system stronger.
43. *Why We Sleep* (Walker): sleep replays and consolidates the day.

## Where to start, if Max wants one (my recommendation)
A thin **sleep pass**, combining ideas 2, 3, 8 and 13: `brain/sleep.ps1`, run by hand at the end of a session. It
lists facts found in 2 or more memory places (a minhash over the .md files), files never read in 30 days, and the
Merkle root. It writes a REVIEW list and moves nothing: Max says yes per item. That earns trust before any automation.
