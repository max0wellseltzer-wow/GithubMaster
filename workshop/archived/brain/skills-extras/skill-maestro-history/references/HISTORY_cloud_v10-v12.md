---
name: skill-maestro
description: SKILL Maestro - choose and actually use the best skills from the user's 669-skill library for the task in front of you, without cutting corners. Use this whenever the user says "use /skills", "use your skills", "consider our skills", "use your full array of skills", "which skills", "/skills", or asks for the most useful, inspiring, fascinating or favourite way to do something, and whenever a task is big enough that picking the wrong approach would waste a cycle. It reads the task several ways (as written, the full text of every SKILL.md, the library's own pairing network), places the task in the project's phase map, lays the work out as UNDERSTAND -> BUILD -> VERIFY -> LAND, weighs fit before ease, records which SKILL.md files were really read, remembers which picks were wrong on similar tasks, and lists skills that are new since the last look. Pairs with skill-finder, skills-index, skill-graph, skill-compose, skill-foundry, skill-health, max-lexicon.
---

# SKILL Maestro

the user kept writing "use your /skills" because a 669-skill library only helps if the right skills are picked for
the job and then really used. A keyword search is a good net and a poor judge: on his own past prompts it puts an
acceptable skill first about 1 time in 6, yet in its top 40 about 7 times in 10. So the Maestro widens and
deepens the net, hands you the pool to judge, places the task in its context, and keeps receipts so "I used the
skills" is checkable.

## v12, 2026-10-20: the Maestro run on itself (toward a shareable, perfected Maestro)

What came before: v8 measured the method (cards, taste, learning per question, the baton, STABLE picks, the forward
log), v10 made it run in cloud sessions, v11 widened the pool to every skill. the user: "use /skill maestro on skill
maestro, our eventual goal is a shareable and perfected Skill Maestro". The sheet on itself (run ab0fdc973a) chose
skill-maestro, skill-finder, open-steps-sweep, read-as-brief, vantage-rotation and two Noibu e-commerce plugin
skills, one ROLE_ADDED as the checker on the words "find evidence", both disabled here. Each flaw became a fix:
- **HEALTH gate.** Each pick's own `--selftest` runs from a neutral folder (cached by hash in `health.json`); a FAIL
  or TIMEOUT is swapped for the next fit that passes (HEALTH_SWAP) and shown BROKEN. A pick that cannot pass its own
  test is not a pick. Measured need: on 2026-10-20 skill-health found 144 of 671 tools failing on Linux.
- **The checker must be runnable here**, and a plugin skill may take the verify role only when the task names the
  plugin. Re-run on the same task the checker is `anthropic-skills:skill-creator` (measures skill performance).
- **Built-in skills** (simplify, code-review, dataviz, ...) join the pool from `builtins.json`, a hand-kept snapshot
  of the session listing, since they live inside the claude program, not on disk; the sheet says "run it as /name".
- **ON THE PC ONLY**: skills in the cards but not on this machine (17 on 2026-10-20) are listed, so a cloud session
  knows what it is missing instead of silently never suggesting them.
- **Standalone** (shareable): without skill-finder and core-skill-pin the Maestro uses its own MiniFinder (the same
  TF-IDF shapes, no core pins) and says STANDALONE instead of stopping with NO_FINDER.
- **Stability re-rank, tried and kept off**: an unstable pick yielding to a STABLE near-tie changed nothing on the 58
  held-out prompts (@1 13, @3 17, pool@40 46 both ways), so `STABILIZE = False`; the marker stays display-only.
- Picks judged on the subject: vantage-rotation WORKS (the plan was blind from PAST, hence this paragraph's first
  line), read-as-brief WORKS (purpose: a Maestro that works anywhere and picks well), open-steps-sweep MISFIT in the
  cloud (ASKS 0 on a transcript of 70+ asks: sweep.py does not read the cloud transcript shape; an antibody and a
  bug for its owner), the two Noibu picks MISFIT (antibodies).
Selftest 47/47; selfcheck 5/5.

## v12b, 2026-10-20: every kind of task, every kind of person (the user: "think about the needs of all people")

Read first: `WELCOME.md` (the 5-year-old version) and `SHARING.md` (install on any library). What changed, each with
a check in `--selftest` (56/56) and the command tour (`selfcheck/tour.py`, 36/36 invocations):
- **Goals and limits before choosing.** `MAESTRO_PROJECT.md` (`GOAL:` / `LIMIT:` lines) or, failing that, CLAUDE.md
  (opening paragraph; bullets under a heading that names limits or rules). The sheet opens with them; an ask that
  shares a limit's words prints `TASK vs LIMIT` (the work itself may be forbidden); a pick that does is flagged
  LIMIT, never swapped (paper-only shares every word with "no real orders" because it is the guard for it).
- **1 to 22 picks by the task's size**: two per sentence, one for four words or fewer, never more than the
  candidates within reach of the best fit; `--top N` still overrides. The PICKS line says why.
- **How to use each pick on this task**: one paste-ready line per pick (run, feed, expect, assumes, not for, cost,
  side effects, then `fit`), and a CONDUCTOR PROMPT that a working session can paste whole.
- **The spectrum.** The task's kinds (ANALYZE, BUILD, CREATE, ROLEPLAY, WRITE, TEACH, DECIDE, RESEARCH, COMMUNICATE,
  OPERATE, DATA, PLAY) from its own words; creative kinds get their own phases (CAST -> VOICE -> PLAY -> DEBRIEF for
  role-play, FRAME -> GENERATE -> SELECT -> POLISH for creation, ...), weigh tools and documents alike (the tool bonus
  was the engineer's taste), and get a critic instead of a checker. The SPECTRUM line counts the library's skills per
  kind and says THIN where a new skill or a plugin is needed.
- **Consent.** SIDE EFFECTS lists the world-changing verbs in a pick's description (delete, push, post, send, pay...):
  ask before it runs. Picks switched off here yield to a near-tie that can run (OFF_HERE), and stay in the pool with
  their switch.
- **`--brief`**: the sheet cut to what the work needs (21 lines instead of 53 on a teaching ask).
- **`builtins --refresh`**: asks the claude CLI (`claude -p /context`) which built-in skills this version has and
  rewrites `builtins.json` (names from the CLI, descriptions kept; a new name gets a placeholder). No hand editing.
- **Owner, not the user**: output names "the owner" (`MAESTRO_OWNER=the user` restores the name); `--by user` rates.
- **Measured**: the analytical 58 are unchanged with the kinds on or off (@1 13, @3 17, pool@40 46). A new creative,
  role-play and teaching probe set (`probes_creative.tsv`, 15 prompts, written before tuning, optimistic like DEV):
  @1 12/15, @3 13/15, pool@40 15/15, the same with or without the kinds: the kinds changed the phases, the critic
  and the fairness to documents, not the first pick on these prompts.
- **The council on the design** (outsider-council, bystander-eye, council-of-views, jury-of-twelve, negative-space,
  customer-eye, beginners-eye, devils-advocate, future-self, view-from-zero, means-ends-swap, kingdom-sweep): the
  nurse found no dose, monitoring or consent (hence COST and SIDE EFFECTS), negative-space no success measure
  (hence the creative probes), beginners-eye three undefined words (hence WELCOME.md), future-self a one-way door
  in changing the phases (hence analytical kinds keep theirs).
- **cloud-port-audit** was born from the day's 144 failures (skill-foundry, 5 gates), the Linux mirror of
  windows-port-audit; it found a latent crash in declared-count, now fixed.

## v11, 2026-10-20: every skill, not only the custom library

the user: "maestro needs to be able to suggest any and all /skills". The pool now also holds the account's
claude.ai-synced skills (run as `anthropic-skills:NAME`) and every installed plugin's skills (run as
`PLUGIN:NAME`, found through `installed_plugins.json` on the PC and `~/.claude/plugins/synced` in the cloud): 966
skills in a cloud session on 2026-10-20. Built-in skills (simplify, dataviz, ...) live inside the claude program,
not on disk, so they are still out of reach. Nothing is left out for being switched off: a pick that cannot run as
things are set prints `OFF HERE` with the exact setting that turns it on (a disabled plugin's `enabledPlugins`
key, or a skillOverrides "off"), or follow its SKILL.md by hand. `--custom-only` searches the custom libraries
alone. At most 8 NEW skills join one pool (NEW_MAX), so the first run after a library grows is not flooded.
Held-out eval (58 prompts, labelled with custom skills only): all skills @1 12, @3 18, pool@40 42;
`--custom-only` @1 13, @3 17, pool@40 46, the same as v10.

## v10, 2026-10-20: it works in cloud sessions, and their ratings survive

Before v10 a cloud session (claude.ai/code) could not use the Maestro at all, and anything it learned died with the
container. Fixed, each with a selftest check (42/42), and the held-out eval unchanged (58 prompts: @1 13, @3 17,
pool@40 46, the same before and after):
- **NO_FINDER in the cloud.** The repo keeps `core_pin.py`, `core_triggers.json` and `probes_heldout.tsv` in
  `core-skill-pin/`, not `skill-finder/`; the Maestro now looks in both.
- **Ratings lost in the cloud.** With `CLAUDE_CODE_REMOTE=true` the ledger is `shared/skill-maestro/ledger.jsonl`
  in the repo (caches stay in the home folder). Commit it with the work. `.gitattributes` gives it `merge=union`,
  so two sessions' rows both survive a merge; rows are read once each, in time order.
- **The PC never saw cloud ratings.** Every copy, PC included, now also reads that repo ledger, so cloud ratings
  reach the opening book, the antibodies and `forward` with no import step. `--state DIR` still stands alone.
- **Blind to skillOverrides.** The project's `.claude/settings.json` lists 599 library skills `name-only` (Claude can
  still run them: nothing changes). A skill set `"off"` leaves the pool (SWITCHED OFF line); a
  `"user-invocable-only"` pick is marked MAX_TYPES, because only the user can start it with `/name`.

## Start here: the Conductor's Protocol (v8)

`references/PROTOCOL.md` is the whole method in two parts, for any human or AI, with or without the tool:
**A, choosing:** SUBJECT (name it, cut it narrow) -> QUESTIONS (which of 14) -> CANDIDATES by meaning (skill cards:
questions, input kind, assumptions; one broken assumption removes a skill) -> TASTE (optional, UNCALIBRATED) ->
COMMIT 4-6 with a use plan -> pause point -> USE -> VERDICT (works / misfit, from a run on the subject) -> LEARN
(per question). **B, using the result:** the ranking is organized, not verified; menus are ideas; a verdict travels
with its evidence; before reporting, re-read the person's own words since the work began (open-steps-sweep).

What v8 measured (bench and pre-registration in `skill-maestro-workspace/experiments`, every row hashed first):
- **Skill cards** for all 687 skills (`cards/cards.jsonl`), written by six agents that read every SKILL.md; a second
  reader judged 30 at random: questions 24 right / 6 partly / 0 wrong, input kind 27/30 (3 fixed), assumptions
  29/30, probes 30/30 (E30). The sheet prints each pick's card.
- **Cards do NOT rank** (E29): re-ranking by card questions lost to the word ranking on the 49 DEV prompts (@1 14 vs
  19, @3 19 vs 22); 14 questions are too coarse (202 skills share VERIFY_CLAIM). Their value is the `assumes` field.
- **Taste** (null contrast) identifies what a tool reads (CONSTANT, LEXICAL, STRUCTURAL, SIZE_ONLY: E33 4/4) but not
  whether a rich lens's answer is useful at this scale (E27 7/9, E28 10/15: FAIL). Its verdict prints UNCALIBRATED.
- **Learning per question** (`score --questions ...`) plus novelty out of the ranking: ratings teach (reworded DEV @3
  19 -> 22) and untouched tasks no longer drift (13/36 -> 5/36 first picks moved; E31, E32). The curiosity pick is a
  Thompson draw from each pool skill's record on the run's questions.
- **The baton** (crafting pass 1): `plan RUN SKILL --on SUBJECT "what it should find"` records each pick's use-plan
  line; `baton RUN` shows the run's place in the protocol, both pause points and the next move. Its first real use
  showed a use plan that existed only as a file, never in the ledger.
- **STABLE picks** (crafting pass 2, E34 PASS): each pick is re-scored with one sentence of the task left out; a pick
  that survives >= 75% of those readings is marked STABLE. On DEV, STABLE picks were labelled-good 11/34 (32%) vs 24/260
  (9%) for the rest, Fisher one-sided p 0.0006. Display only. It does not fix E06 (the off-topic sentence): the most
  stable pick survived it on 2/49 prompts.
- **The forward log** (v9a; PREREG Amendment 15, written before any forward data): every score freezes, at decision
  time, the task, the code hash, the menus and skill-finder's own top 3. When the user rates in chat, record it at once:
  `maestro.py rate last menu:A --by max topic=<0-5> "<his words>"` (or a skill instead of the menu). `maestro.py
  forward` scores Maestro and the finder only on runs he rated afterwards, with Wilson intervals, per code version,
  and an exact McNemar test from 10 rated runs on. This is the independent test set: it is the number to improve.
- Not built yet, named so nothing is lost (from `research_beyond_keywords_2026-10-18.md`): agreement across two
  shuffled candidate orders before a pick counts; an index of real past queries with leave-one-out; a transition
  graph of which skill follows which, mined from transcripts; coverage scoring for multi-question tasks.

## Before anything: plan the use, then prove each pick works on THE subject (v7)

the user, 2026-10-18, after a run where two of five picks never worked on what he asked about: "not one of them
includes checking if the SKILL you select actually works on the task at hand". So, before reading deeply or
building on any pick:
1. **Name the subject** in one line: the exact file, section, data or code the task is about. Aim each lens at the
   narrowest part of it that the work actually needs (a 3,300-line plan saturated every whole-file lens; the same
   lenses on the two execution blocks found four real gaps).
2. **Write the use plan**, one line per pick: what it will be run on, what kind of input it takes, what you expect
   it to find, and what that would change in the work. A pick you will not run on the subject is not a pick.
3. **Run it on the subject**: `maestro.py try <run> <skill> -- <its command on the subject>`.
4. **Judge it on the task, not the exit code**: `maestro.py fit <run> <skill> works|misfit "why"`. "works" needs a
   TRY. A misfit is dropped, the next pick takes its place, and it becomes an antibody for similar tasks.
5. Keep about 4-6 picks: one or two best fits (menu A) plus one or two creative ones (menus B-D). Saturating
   everything finds nothing; one safe literal set got 3/10 from the user.
Good ratings (`rate useful`, Claude's metrics above 1) are refused until the pick has FIT works; a run is not
CLOSED until every pick has a FIT verdict. Claude may call its own pick a misfit, never a success on its own word.
A keyword check for "wrong input kind" was built and withheld (bench E26: it missed the very misfit it was built
for, whose description claims "numbered plans" but which assumes rows cite only ids above them). Only running the
pick on the subject catches that.

## The six moves

1. **CONSIDER, wide and deep.** From the project folder run
   `python ~/.claude/skills/skill-maestro/maestro.py score "<the task in the user's words>" --pool` (in a cloud session,
   which has no user library: `python .claude/skills/skill-maestro/maestro.py ...` from the repo root).
   The task is read three ways and the rankings fused: as written; against the full text of every SKILL.md
   (the finder reads only one-line descriptions); and through the library's own network of "Pairs with" links,
   so a skill the leading hits all pair with rises even when the task never names it. Every NEW skill that matches
   at all, and any skill that was useful on a similar past task (the opening book), joins the pool.
2. **CONTEXT.** When the folder holds a phased plan (Autotrade's plans/PLAN.md with §0), the sheet opens with
   where the project stands (each phase's status), the first phase still open, and the plan cards the task
   touches with their phases. Work that ignores its phase is how plans drift; read these lines first.
3. **WEIGH, fit first.** The printed ranking is evidence, not the verdict. Read the pool and judge each candidate
   on fit (does it do what this task needs?), usefulness (a tool [T], its record), fascination (would it show
   something new?) and favour (one the user likes). Fit comes first; the other three only break near-ties. The line
   PLAIN READING ADDS lists what the task finds once its asking-words ("use your full array of skills...") are
   dropped; judge those too, because both GT175 test runs needed that reading.
4. **SELECT without cutting corners.** An easier skill may take a place only when it is actually more called for:
   its fit is within a whisker of the better tool, or its record says it works here. The tool names the rest
   EASIER_NOT_CALLED_FOR; take that as a sign you were about to coast. A third skill from one family yields to a
   near-tie from another (DIVERSITY). A skill rated `wrong` on a similar task is held out (ANTIBODY). If no
   chosen skill can make the work fail a check, the best checker in the pool is added (ROLE_ADDED: verify).
5. **UNDERSTAND before using.** The sheet prints each SKILL.md's length so the reading cost is visible. Read
   each one, then `maestro.py read <run> <skill> ...`. A skill you have not read cannot shape the work.
6. **CONSTITUTE and USE, in phases.** The AGENDA line lays the work out as UNDERSTAND -> BUILD -> VERIFY -> LAND,
   each phase staffed by the best chosen (or pooled) skill that serves it; an empty phase says so. When the tools
   declare inputs and outputs, wire them with skill-compose (`skill_compose.py check`, then `run --receipt`).
   FIRST MOVE prints the first runnable command from the lead skill's own SKILL.md: do it now. STAY INSIDE repeats
   the task's own limits ("do not start the plan", "only", "never"); the chosen skills work inside them.
   Afterwards rate what happened: `maestro.py rate <run> <skill> useful|fascinating|favourite|unused|wrong`.
   Ratings feed the opening book and the antibodies, which is how the Maestro learns the user's work.

## When NOT to use it (steelman of the case against, 2026-10-18)

The strongest case against the Maestro, rebuilt by the steelman skill from its own numbers: its first pick is no
better than skill-finder's (4 vs 5 of 29 untouched prompts); a score costs seconds, not milliseconds; its weights
were chosen from 72 sets on 49 prompts; and test runs without any skill also found strong approaches. So:
- a one-line need ("is there a skill for X?") goes to skill-finder, or to `score --quick` (the finder's ranking
  with the Maestro's receipts and context);
- a task Claude can plainly do in one step needs no skill sheet at all;
- the Maestro is for work worth a cycle, where the receipts, the phase context, the passed-over skill and a wider
  net change what gets built.

## Triggering, measured (skill-creator's optimizer, 2026-10-18)

With 669 skills installed, Claude reached for the Maestro from its description 0 times in 10 should-trigger
prompts (2 runs each), with the current description and with the optimizer's rewrite alike; the 10 near-miss
prompts correctly never triggered it. So the description is not what makes it run. What does: the memory note
that tells every Autotrade session to run it when the user says "use /skills"; the user typing `/skill-maestro`; and
skill-finder's core pins ("consider our skills", "full array of skills", "best skills for", "custom skills"),
which put it first when a session asks the finder. Pins that collapse to the single word "skill" were tried and
removed: core_pin's own check flagged them, and they hijacked unrelated questions.

## Rules from the user's own protocols (v4, 2026-10-18)

Read from SLOPOG and SLOPprotocols (read-only; study files in the workspace, `research_slopog_2026-10-18.md` and
`research_slopprotocols_2026-10-18.md`). Each is enforced by the tool, not by good intentions:
- **Excitement tax.** Fascination may help choose but is never evidence: a `fascinating` (or `favourite`) rating
  never feeds the opening book, and at most one pick per sheet may owe its place to the fascination/favour bonus.
  That pick is marked FASCINATION PICK and gets one extra check before use; a second such pick is replaced by the
  next best fit (EXCITEMENT_TAX).
- **Self-report is not evidence.** `rate ... useful|fascinating|favourite` is refused (RATE_REFUSED, exit 3) unless
  that skill's SKILL.md was read in that run. A `wrong` rating may carry its reason: `rate RUN SKILL wrong <why>`.
- **Audit debt.** Earlier runs whose picks were never rated are listed at the top of the next sheet (AUDIT DEBT),
  so the feedback loop cannot quietly starve.
- **Organized is not verified.** The ranking is labelled ORGANIZED; each pick carries a grade: S1 rated useful on
  a similar task, S2 read at its current version, S3 unread.
- **Settings are a dial panel.** `maestro_dials.md` holds every knob in the user's CROSS_POLLINATION_SETTINGS format:
  the rows must number EXPECTED_DIALS and the LOCKED spine (fit-first margin, excitement tax, read-before-rate,
  audit debt, the ORGANIZED label, capped bonuses) may not change, or the tool halts (HALT DIAL_COUNT /
  LOCKED_DIAL_CHANGED, exit 4). Every run row in the ledger carries the panel's hash. Tune an unlocked dial,
  run `eval`, keep it only if the held-out numbers do not fall.
- **Small beats big.** the user's 2026-08-27 blind pilot found the small protocols most useful, and usefulness fell as
  protocol size grew; so the sheet stays short and the apparatus lives in the ledger.

## Purpose, reflection and the encore (v5, the free pass)

- **PURPOSE** (motivation as focus): when the folder holds a phased plan, the sheet says how the task serves the
  first phase that work can move ("this serves phase 3 Honest testing through GT175"), or, plainly, that it does
  not touch that phase's cards and asks for one line on why it is worth doing now. Phases that wait on the user (his
  anchor code, his signature) are listed apart, because no amount of work moves them.
- **`reflect`**: the Maestro looks back over its ledger: what proved useful, the keyword traps it has learned (each
  `wrong` with its reason), the **wallflowers** (skills that sit in the pool again and again and are never chosen:
  the curiosity queue of the library) and the **duets**.
- **Learned duets**: two skills rated useful in the same run become an edge of the network the Maestro walks, so
  the library's map grows from real use, not only from what the skills' authors wrote.
- **`encore [RUN]`**: the conductor across a session. Each run records its agenda; encore marks a phase done when
  its skill was read and rated, names the next phase with its exact command, offers one wallflower as the curiosity
  pick (excitement tax: one extra check before trusting it), and says CLOSED when every phase is done. This is
  the user's "keep going, chain the queue" built into the tool: the next move is always written down.

## Menus and the user's metrics (v6)

the user (2026-10-18): rate picks on "your fascinatinon, your enjoyment, your fun, your feelings, your love, your
curiosity, your motivation, your creativity, your full abilites, ON TOPIC generation, On topic research, relivent
task doing, relivent research, your relivent understandings and conceptions", and "maybe you should offer multiple
based on diffrent Ideas you have".

- **MENUS**: every sheet offers five answers from one pool, one idea each, and no skill appears in two:
  **A FIT** (the conductor's pick), **B CURIOSITY** (never chosen in any run; taxed), **C CREATIVE** (one skill per
  family not in A, builders first), **D RESEARCH** (two readers and a checker), **E LOVED** (the user's best-rated skills
  by his topic metrics; empty until he rates). Show the user the menus; let him pick or rate.
- **Metrics, 0-5**. INNER: fascination, enjoyment, fun, feelings, love, curiosity, motivation, creativity,
  abilities. TOPIC: generation, research, task, relevant_research, understanding. `inner=4` or `topic=5` fills a
  group; a named metric overrides its group. `--by` is required: a rating is never attributed silently.
- **Who counts as evidence**: only the user's TOPIC ratings feed memory (>= 4 is the opening book, <= 1 an antibody; a
  good menu vouches for its members). Claude's ratings are self-reports, S3, never evidence: Claude cannot grade
  its own homework. Claude may rate only what it read in that run (RATE_REFUSED otherwise).
- **Calibration**: `metrics` compares Claude's numbers with the user's on the same targets and prints SELF_INFLATION when
  Claude rates itself more than 1 point above the user over 3 or more shared targets. The detector's own error rates were
  measured (bench E14): false alarm 0.0 at no bias, power 0.96 at +2, 0.80 at +1.5, 0.32 at +1.

## The experiment bench (v6)

`skill-maestro-workspace/experiments/`: `PREREG.md` (the pass criteria, hashed before the first run),
`run_experiments.py` (E01-E25, fresh temporary state, fixed seeds, never touches the frozen TEST prompts: a guard
halts with TEST_TOUCHED), `results_*.json`. Run it after any change to maestro.py:
`python run_experiments.py [--only E09,E13]`. Its first run found a real bug: the no-corner-cutting rule held only
between neighbours, so a chain of small steps lifted a skill above one that fit better by more than the margin
(8 of 2000 random pools). select() now holds the rule for every pair.

Run 2 (2026-10-18, after the fixes; `results_run2.json`): 20 PASS, 3 FAIL, 2 REPORT. What it says, plainly:
- Holds: same answer twice (E02); asking-words do not pull it off the task (E04: @3 22 -> 22, the finder 22 -> 16);
  typos cost it about what they cost the finder (E05); a keyword-stuffed skill never reaches the top 3 (E08, 0/49);
  no corner cutting in 2000 random pools (E09); at most one fascination pick per sheet (E10); menus distinct (E11);
  the inflation detector's false alarm 0.0 and power 0.96 at +2 (E14); every rating gate (E15); dial tamper halts
  (E16); 0.42 s per score once built (E17); no force on 300 nonsense tasks, 220 distinct first picks (E18);
  append-only ledger (E21); encore closes (E22); TEST untouched over 2006 scored prompts (E23); and the bench has
  teeth: six planted mutants, six caught (E24).
- Fixed by the bench: a NEW skill that fits was pooled but not chosen, because the network reading paid every
  linked skill and an unlinked one nothing (E07 run 1 FAIL; now chosen, rank 4; DEV numbers unchanged). the user's
  metrics taught nothing and even hurt (E13 run 1: @1 12 -> 7) because they reached only the memory; they now join
  the record and teach exactly as `rate useful` does (@1 12 -> 17).
- Still FAIL, kept as found: an off-topic sentence changes the first pick on 26 of 49 prompts (E06; the finder 24),
  so judge the pool, not rank 1; ratings teach (+5 @1) but less than the +5 @3 bar and they bleed into unrelated
  tasks (13 of 36 never-rated tasks changed their first pick: the record is per skill, not per kind of task);
  E25's pre-registered sign test was the wrong test for 0/1 hits (it calls every miss a loss). Post-hoc, labelled
  (`e25_posthoc.json`, Poisson-binomial tail): menu A finds a labelled skill 19 times against 5.0 for random picks
  from the same pool (p 4e-8); menus B, C, D do not beat random on labels (p 0.12, 0.23, 0.39). They serve other
  ideas (curiosity, mix, research); only the user's ratings can show whether they earn their keep.
- v7 runs 3-4 (`results_run3.json`, `results_run4_gates.json`): the FIT gate passes every E15 row; E26 (the keyword
  "input kind" flag) FAILED its pre-registered test and is withheld; run 3 found the new gate had shadowed the read
  gate (mutant M2 survived), and a pre-registered E15 row now tests reading on its own: 6/6 mutants caught again.
- On DEV (tuning data, optimistic): @1 19 vs the finder's 13, exact McNemar p 0.070, bootstrap 95% interval of the
  difference [+1, +11]; @3 22 vs 22.

## How the user helps most

The measurements rest on few labelled prompts (78; the untouched half is 29, where 4 vs 5 correct is noise). The
file `C:\Autotrade\LABEL_ME_skill_maestro_2026-10-18.md` holds 60 of his real prompts, each with 8 shuffled
candidates: ticking the good ones (and naming a missing one on the `other:` line) becomes a new, independent test
set (`python make_label_file.py --read LABEL_ME OUT.tsv` in the workspace). Rating picks after use
(`maestro.py rate`) feeds the opening book and the antibodies.

## What to show the user

A short score sheet, not the whole pool: the chosen skills in phase order with one line of why each, the
strongest skill passed over and why, any NEW skills, the context line that matters, and the first move. Then do
the work; the sheet exists to start work, not to replace it.

## When nothing fits

Say so and offer a new skill through skill-foundry; its gates check that it is not a duplicate and that it
computes something.

## The tool

```
python maestro.py score "task" [--top 6] [--pool] [--graph] [--json] [--project DIR] [--state DIR]
python maestro.py read <run> <skill> [...]          # receipts for SKILL.md files actually read
python maestro.py rate <run> <skill> <rating>       # useful | fascinating | favourite | unused | wrong
python maestro.py new                               # NEW / CHANGED / REMOVED skills since the last look
python maestro.py eval [--probes FILE] [--plain]    # finder vs maestro: @1, @3, pool@40; written to the ledger
python maestro.py trend                             # every past eval with the code hash it ran on (kaizen)
python maestro.py selfcheck                         # selftest, health, graph, findability, eval: one skill-compose pipeline with a receipt
python maestro.py score "task" --quick              # the finder's ranking + the Maestro's receipts and context
python maestro.py score "task" --budget 300         # share 300 reading lines across the chosen skills (osmosis-style)
python maestro.py reflect                           # useful, traps, wallflowers, duets
python maestro.py encore [RUN]                      # the next move of a run, phase by phase, until CLOSED
python maestro.py rate <run> <skill|menu:A..E> --by max|claude inner=4 topic=5 curiosity=3 ... [why]
python maestro.py metrics                           # the user's metrics board: menus by idea, by the user and by Claude, calibration
python maestro.py try <run> <skill> -- <command on the subject>   # FIT: run the pick on the task's real subject
python maestro.py fit <run> <skill> works|misfit "why"             # works needs a TRY; misfit is an antibody
python maestro.py taste <run> <skill> --subject FILE [--question Q] -- <command with {subject}>   # null-contrast probe
python maestro.py score "task" --questions FIND_GAPS,ORDER   # the task's questions: the record reads only those
python maestro.py close <run> "why"                 # a run never used for work leaves the audit debt
python maestro.py --selftest                        # 35 checks (dials, margin, metrics, menus, FIT gate, taste, cards, per-question record, ...)
```

Pure stdlib. It loads skill-finder (`find_skill.py`, `core_pin.py`), skills-index (`build_index.py`), skill-graph
(`skill_graph.py`) and max-lexicon (`glossary.json`) from sibling folders, so it improves whenever they do.
Options may stand anywhere on the line. Run from inside a project (or pass `--project`) and the project's own
`.claude/skills` is searched too. In a cloud session the ledger is the repo's `shared/skill-maestro/ledger.jsonl`
(v10, above), which the PC also reads. Otherwise state lives in `~/.claude/skill-maestro-state`, shared by every copy of the
skill and never inside a skill folder (skill-sync-audit showed a state folder inside the skill would be mirrored
or committed): `ledger.jsonl` (append-only runs with their task words, reads, ratings, evals), `registry.json`,
`favourites.json` (optional), and caches of the full-text index and the network keyed by the library's hash. A
score takes about 6.6 s cold and 3.2 s once cached (measured 2026-10-18). The reading budget gives each chosen
skill an equal share of the lines, reads small skills whole and hands their unused lines to the rest, and the
shares always sum to the budget (water-filling; the conservation idea is the osmosis skill's).

## Measured (2026-10-18; workspace `skill-maestro-workspace`, every number from a file there)

| set | skill-finder @1 / @3 / pool@40 | Maestro @1 / @3 / pool@40 | note |
|---|---|---|---|
| frozen TEST half of the held-out prompts (29) | 5 / 7 / 21 | 4 / 7 / 23 | opened once, after tuning (`tune_v3_TEST.txt`) |
| all held-out prompts (58; half was used for tuning) | 9 / 14 / 40 | 11 / 16 / 44 | `maestro.py trend` |
| DEV used for tuning (49) | 13 / 22 / 37 | 19 / 22 / 40 | 72 weight sets tried (`tune_v3_dev.txt`); optimistic |

What this means, plainly: the Maestro's net is wider than the finder's on untouched prompts (23 vs 21 of 29), and
its first pick is no better (4 vs 5). That is the design: the gain lives in step 3, your judgement over a better
pool, plus the receipts, context and phases the finder does not give. skill-finder stays the quick answer for a
one-line need; the Maestro is for work worth a cycle. The 2026-10-18 test runs (3 tasks, with and without the
skill) passed 18/18 checks with it and 14/18 without; the gap was receipts and naming a passed-over skill.

Synthetic queries per skill (doc2query: the method with the largest published gains, Re-Invoke, Toolshed):
written once for all 687 skills by six subagents that never saw the probes, 4,122 queries, filtered Doc2Query--
style. As a fused reading they LOWERED DEV first picks (19 -> 14 at weight 0.5, 11 at weight 1; strict filter
the same; `tune_intents_dev.txt`), so dial M10 stays 0. They earn their keep another way: each pool line shows one
of them ("e.g. 'this result looks too clean, help me suspect it before i believe it'" for doubt-mind), so the
judge sees what a skill is for in a user's words. The noise-pick-force test found no forcing either: on 300
nonsense tasks the fused Maestro spread its first picks over 221 skills (finder 223; `force_test.json`).

Readings that did not earn their place, kept out of the fusion with their evidence: the user's lexicon expansion and
pseudo-relevance feedback (no DEV gain once the full-text reading was in), and the asking-words-stripped reading
(lowered held-out recall from 40 to 38-39; it is shown as PLAIN READING ADDS instead). Design notes, the twelve
outside ideas and their verdicts: `references/brainstorm_2026-10-18.md`.

## Uses and limits

- Bonuses multiply fit and are capped, so a favourite cannot carry a skill that does not fit.
- The opening book and antibodies need ratings; with an empty ledger they do nothing. Rate after use.
- The phase roles are read from words in each skill's name and first sentence; a skill can serve two phases or
  none. The agenda is a starting order, not a contract.
- The context lines appear only in a folder with plans/PLAN.md; elsewhere the sheet is generic.
- n is small (29 untouched prompts): a 2-prompt difference is within noise. Keep adding real prompts to the probe
  files and re-run `eval`; a change whose held-out numbers fall is reverted.
