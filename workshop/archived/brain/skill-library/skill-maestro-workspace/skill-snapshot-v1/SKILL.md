---
name: skill-maestro
description: SKILL Maestro - choose and actually use the best skills from Max's 669-skill library for the task in front of you, without cutting corners. Use this whenever Max says "use /skills", "use your skills", "consider our skills", "use your full array of skills", "which skills", "/skills", or asks for the most useful, inspiring, fascinating or favourite way to do something, and whenever a task is big enough that picking the wrong approach would waste a cycle. It considers a wide pool, weighs fit before ease, records which SKILL.md files were really read, keeps a ledger of what worked, and lists skills that are new since the last look. Pairs with skill-finder, skills-index, skill-graph, skill-compose, skill-foundry, skill-health.
---

# SKILL Maestro

Max kept writing "use your /skills" because a 669-skill library only helps if the right skills are picked for
the job and then really used. A keyword search alone gets the first pick right about 1 time in 6 on his own
past prompts (9 of 58 held-out probes), yet an acceptable skill is in its top 40 for 40 of the 58. So the
search is a good net and a poor judge. The Maestro uses the tool as the net and you as the judge, and it
keeps receipts so "I used the skills" is checkable.

## The five moves

1. **CONSIDER, wide.** Run
   `python ~/.claude/skills/skill-maestro/maestro.py score "<the task in Max's words>" --pool --graph`.
   The pool holds the finder's top 40, the graph neighbours of the leaders, and every NEW skill that matches at
   all, because a skill nobody has tried yet is exactly the one a habit would skip.
2. **WEIGH, fit first.** The printed ranking is keyword evidence, not the verdict. Read the pool lines and judge
   each candidate on:
   - **fit:** does it do what this task needs?
   - **usefulness:** does it ship a tool [T]; how has it rated on the ledger?
   - **fascination:** would it show something new?
   - **favour:** is it one Max likes?

   Fit comes first. The other three only break near-ties.
3. **SELECT without cutting corners.** An easier skill (doc-only, shorter, already familiar) may take a place only
   when it is *actually more called for*: its fit is within a whisker of the better tool, or its record says it
   works here. Say which, in one line. If you would pick an easy skill over a better-fitting one, the tool's
   rule names it EASIER_NOT_CALLED_FOR. Take that as a sign you were about to coast.
4. **UNDERSTAND before using.** Open each chosen SKILL.md, read it, then record it:
   `maestro.py read <run> <skill> ...`. This keeps a selection from becoming name-dropping: a skill you have not
   read cannot shape the work.
5. **CONSTITUTE and USE.** Put the chosen skills in order as a short agenda: first understand, then build, then
   verify. When their tools declare inputs and outputs, wire them with skill-compose (`skill_compose.py check`,
   then `run --receipt`). Do the first move now, not after more planning. Afterwards, rate what happened:
   `maestro.py rate <run> <skill> useful|fascinating|favourite|unused|wrong`.

   Ratings are the feedback loop. Next time the weights lean on what really worked, which is how the Maestro gets
   better at Max's work specifically.

## What to show Max

Show a short score sheet, not the whole pool:
- the chosen skills in order, each with one line of why;
- the strongest skill you passed over, and why;
- any NEW skills it surfaced;
- the first move.

Then do the work. The sheet exists to start work, not to replace it.

## When nothing fits

If no pooled skill fits, say so and offer a new one through skill-foundry. Its gates check that it is not a
duplicate and that it computes something, so the library grows on purpose rather than by accident.

## The tool

```
python maestro.py score "task" [--top 6] [--pool] [--graph] [--json]
python maestro.py read <run> <skill> [...]          # receipts for SKILL.md files actually read
python maestro.py rate <run> <skill> <rating>       # useful | fascinating | favourite | unused | wrong
python maestro.py new                               # NEW / CHANGED / REMOVED skills since the last look
python maestro.py eval                              # finder@1/@3, maestro@1/@3, pool@40 on held-out prompts
python maestro.py --selftest                        # 6 checks, incl. "an easy skill with a big fit gap never leads"
```

Pure stdlib. It loads skill-finder (`find_skill.py`, `core_pin.py`), skills-index (`build_index.py`) and
skill-graph from sibling folders, so it improves whenever they do. Options (`--state DIR`, `--top N`, `--project DIR`,
`--pool`, `--graph`, `--json`) may stand anywhere on the line. Run from inside a project (or pass `--project`) and
the project's own `.claude/skills` is searched too, so a skill that lives only there (plan-closure, green-after-red
in Autotrade) is considered. Its state lives in `state/` beside the tool:
- `ledger.jsonl`: append-only runs, reads and ratings;
- `registry.json`: name and SKILL.md hash for every skill;
- `favourites.json`: an optional list of skill names Max likes.

## Uses and limits

- The weights are small on purpose: bonuses multiply fit and are capped. A favourite cannot carry a skill that
  does not fit.
- Ratings and favourites start empty, so for now the tool's ranking equals the finder's (9 of 58 first picks).
  The gain has to come from step 2, your judgement over the pool. Measure it with `eval` as ratings accumulate.
- Pool recall is 40 of 58 at 40 candidates. For the other 18, the right skill was not in the net. When a task
  is unusual, re-run `score` with Max's own words AND a plain restatement.
