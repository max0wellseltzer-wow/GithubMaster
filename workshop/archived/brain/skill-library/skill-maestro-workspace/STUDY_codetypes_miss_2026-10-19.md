# STUDY: the CODE-types miss (2026-10-19)

Max asked for this moment to be kept "as important for study", as an example of what skill-maestro still needs and
how much improvement is needed. Every number below comes from the ledger (`~/.claude/skill-maestro-state/ledger.jsonl`)
or from a command run in this session.

## The task (Max's words, verbatim)

1. "okay I just had a brilliant idea for around 12 or so skills of one family, The idea is "CODE types" We partition
   the act of coding into 12 or more types of coding that gets a new made up name. ... so we can customize our
   personality, strategy, protocols, actions, STATE, Brainwave pattern, abilities, memory, toolset, context, harness,
   build and everything AND ANYTHING that makes a claude instance unique and distinguishable for that 1 definition
   ... Is this perfectly clear?"
2. "you pretty much got it. The reason we are giving each definition a full profile is so the work can be more
   specialized ... so short sighted thinking doesn't hamper us when we need to plan and create strategic code and so
   we do not over plan the code that needs to be, simple, efficent, and finished quickly. Use /skill maestro on all
   1, 2, and 3 and then from that go with your reccomended."
   (1, 2, 3 = the decisions Claude had named: the partition basis, how strong a profile is (prose or enforced), and
   how a type is chosen (marker, auto or dispatcher).)
3. Mid-run, after Claude had read the sheets' picks: "see there are more relivent skills then that. You need to run
   some fascination and cross pollination types of skills"
4. "we are also going to use this very scenario to as an example of what improvments /skill maestro still needs and
   how much improvement is still needed so jot this moment and everything leading up to it down as important for study"

## What the Maestro did (three runs, code 1c5f5248cd2e)

| run | decision | chosen (top 6) |
|---|---|---|
| 21391a28ea | 1 partition | read-as-human, read-as-code, concept-card, source-labels, read-as-brief, skill-foundry |
| 0061bcd3b0 | 2 profile strength | subagent-preamble, code-kaleidoscope, rules-binding-audit, gray-goo-guard, read-as-spec, autotrade-start |
| a52298b6fc | 3 type selection | skill-compose, read-as-brief, read-as-code, transcript-grep, promise-ledger, reading-dial |

Claude kept 4 of the 18 picks (concept-card, skill-foundry, rules-binding-audit, reading-dial), read them, and started
work. It did not ask for or read the full pool (`--pool`) before judging, which skips move 3 (WEIGH: "read the pool").
That is a process failure on Claude's side, separate from the ranking.

## What actually fit (found after Max's correction, each run on the subject)

| skill | what it gave the design | pool rank in the 3 runs |
|---|---|---|
| epigenetic-switch | the profile architecture: one frozen base (Claude) + an overlay of marks per type; clearing marks reverts | #32 of 40 in run 1; absent in runs 2, 3 |
| reproductive-strategy | a measured strategy per type: `repro.py map` -> static target, cheap defects: clone (quick); static, costly defects: K (strategic); moving target: r (sketch, experiment) | absent from all 3 pools |
| kingdom-sweep | the functional question led to honeybee castes: same genome, fed differently (royal jelly) -> queen or worker, the exact metaphor of the family | absent from all 3 pools |
| word-sex | the made-up names: spatch (sketch x spark), pruner, splicer, intact (intake), crace (face x craft), hack | #38 in run 1 only |
| cross-breed | `choose_operator('skills','1:1')` -> graft: each type is a scion on proven existing skills, not a copy | #37 in run 1 only |
| chimera | distinctness test: 16 draft types as parents, 120 pairs, every pair conflicts on >= 2 of 6 invariants (closest: fix x speed, foundation x nightwatch) | absent from all 3 pools |

So: 6 of 6 useful skills were missing from the top 6, 3 of 6 were missing from the 40-skill pool entirely, and the
best-placed one sat at rank 32. Max's correction named the family ("fascination and cross pollination"), and that
was enough: Claude found all six from their descriptions in one listing.

## Why it missed (hypotheses, each testable)

- **H1 surface words won.** The task text is full of "definition", "marker", "prompt", "type", "profile", "rules",
  so the reading-dial family (read-as-*) and rule/prompt tools ranked first. The useful skills share almost no words
  with the task: epigenetic-switch talks about "genome, marks, overlay, config", chimera about "invariants, clash".
  Test: fraction of the 6 useful skills in the pool when the task is restated by its mechanism ("one base, many
  overlays; partition a space; generate names; test combinations for conflict").
- **H2 no "kind of thinking" reading.** The task is a design/ideation task. The Maestro's 14 questions have no
  GENERATE / INVENT / CROSS slot strong enough to pull the creative families (cards: 202 skills share VERIFY_CLAIM).
  Test: tag the six with a GENERATE question and re-score with `--questions GENERATE`.
- **H3 decomposition ignored.** Max said "on all 1, 2, and 3", and Claude passed each decision as text. Nothing in the
  Maestro splits a design task into sub-needs (partition, naming, profile architecture, distinctness test, coverage
  test), each of which has an obvious skill (kingdom-sweep, word-sex, epigenetic-switch, chimera, demand-scan).
- **H4 Max's standing preference is not a feature.** Max reaches for fascination and cross-pollination families on
  creative work (kingdom-sweep 10-13, cross-breed, oscillatory-stack, "prompts having sex"). Menu E LOVED was empty
  because he rarely rates. His favour exists in transcripts, not in the ledger.
- **H5 the menus did not cover the gap.** B CURIOSITY offered literal-execution, guard-respect, heredoc-promoter: never
  chosen, but also off-topic. Curiosity drawn from the pool cannot reach a skill that is not in the pool.

## How much improvement is needed (the bar this case sets)

On this task the Maestro's recall of the useful set is: top 6: 0/6; pool of 40: 3/6 (run 1), 1/6 (run 2), 0/6
(run 3). A useful Maestro on design tasks should put >= 3 of these 6 in the top 6 of at least one run, and all 6 in
the pool. That is the measurable bar: rerun the same three task texts after any change and report top-6 and pool
recall of {epigenetic-switch, reproductive-strategy, kingdom-sweep, word-sex, cross-breed, chimera}.

## What was recorded

- 12 FIT misfit verdicts (the off-target picks in all three runs), each carrying Max's words, so they become
  antibodies for similar tasks.
- This file. The sample of 60 real coding prompts and the coverage test of the draft types are in the session
  scratchpad (`codetypes/`); their result goes in the CODE-types design page, not here.

## Max's diagnosis (verbatim, same session)

"you are seemingly relying far to much on key words and not enough on conceptual understanding to get Skill maestro
up to my standards. We need some creativity so how do we cause /skill maestro to inspire a little bit of creativity
and even more fascination for the skills available and the skills needed whenever it is invoked."

## PRE-REGISTRATION E35: the concept reading (written 2026-10-19, before the index exists or any result)

Change under test: v10 concept reading (cards/mechanisms.jsonl: `does`, `tags` from cards/vocab.json, `world`, written
by 4 agents never told about this case) + `score --concepts` + WONDER + NEEDED sections.

Procedure:
1. A fresh agent that is NOT told the six skills gets only the three run task texts above (21391a28ea, 0061bcd3b0,
   a52298b6fc) plus two CONTROL tasks, and vocab.json. It writes 3-6 concepts (`tag: text`) and 1-2 analogies per
   task. Its output is saved before any score is run and is not edited.
2. Each task is scored with its concepts. Target set S = {epigenetic-switch, reproductive-strategy, kingdom-sweep,
   word-sex, cross-breed, chimera}.

Pass bars:
- P1 (primary): at least 3 of S appear in the chosen top 6 of at least one of the three runs. Today: 0.
- P2: all 6 of S appear in the union of the three runs' pools. Today: 3 (epigenetic-switch, word-sex, cross-breed).
- P3 (secondary, reported but not a pass bar): S members in chosen top 6 or WONDER, summed over the three runs.
- P4 (control, falsification): over the two control tasks, at most 1 member of S in any top 6.
  Control tasks: "make the nightly cache refresh finish inside its 8 hour window without changing any answer" and
  "find why the Alpaca poller stops writing rows after midnight and fix it".
- P5 (no regression): `maestro.py eval` (no concepts) gives the same @1/@3/pool@40 as before the change, and the
  selftest still passes.

A FAIL on any of P1, P2, P4 or P5 is reported as FAIL and kept, not re-tuned on these same tasks.

## E35 RESULT (pre-registered, code 84788ef9bb6d): FAIL on P1 and P2, PASS on P4 and P5

- P1 FAIL: 0 of S in any top 6. P2 FAIL: the pool union held epigenetic-switch and word-sex (2 of 6; before: 3).
- P3: 1 (epigenetic-switch in T3's WONDER). P4 PASS: 0 of S in the controls' top 6.
- P5 PASS: `eval` 11/58, 17/58, 46/58 before and after; selftest 41/41.
- Blind concepts: `E35_concepts.tsv`. Results: `E35_results.json`.

Diagnosis (per-concept ranks, not tuning):
- The mechanism index works. Where a concept named the operation, the right skill led: overlay-config led to
  epigenetic-switch #1, and name-coin led to word-sex #2.
- Two failures were found:
  (a) Concept leaders were pooled and then lost the fused vote, because 4 keyword readings outweigh 1 concept reading.
  (b) The blind writer restated the task literally, with operations like partition, classify and check. Nothing in
  a literal restatement asks for combining, analogy or invention, so kingdom-sweep, chimera and cross-breed could
  never match. That is Max's diagnosis in numbers: creativity has to be induced on every run, not inferred from the
  task's words.

## v10b (built after E35; every number on the E35 tasks below is POST-HOC, not evidence)

- COVER: an operation concept with none of its top-2 matches chosen gets its best match added (at most 3).
- Analogies no longer produce NEEDED. They print an ANALOGY line to mine with kingdom-sweep instead.
- SPARK, first draft: creative skills ranked by word overlap. It surfaced viewpoint skills, not the six, so the
  draft was a keyword lane again and was dropped.
- SPARK, kept: a panel of the 7 generative operators on every sheet, each listing its members, never-shown first. It
  is modelled on what worked in this session: Max named the families, and Claude found all six from a listing.
  - Post-hoc on the E35 tasks: 5 of the 6 appear in each design run's panel (P3 summed 13, versus 1).
  - P1 and P2 are unchanged FAILs.
  - The panel also appears on the controls by design (a menu, not picks); the controls' top 6 stay clean.
- What is still unproven: whether the panel makes Claude pick and use a creative skill that helps. Only Max's
  ratings on future sheets can show that (`maestro.py rate RUN menu:... --by max`, and `forward`).

## Candidate fixes (not built; for the next Maestro cycle)

1. A mechanism reading: rewrite the task as the operations it needs (partition, name, overlay, combine, stress test)
   and score that too (H1).
2. A GENERATE/DESIGN question in the cards, with creative families tagged (H2).
3. `score --split`: one sub-score per named decision or sub-need, pooled (H3).
4. A favour prior mined from transcripts (prompt-genealogy: which families Max invokes on creative asks), labelled
   as a prior, never as evidence (H4).
5. The curiosity menu draws from outside the pool: one family the pool never touches (H5).
