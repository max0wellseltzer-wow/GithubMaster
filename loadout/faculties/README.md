# Faculties: a domain for GithubMaster
Draft. The name "faculties" lives only in this folder's name and this page, so it can be changed in one move.

## What a faculty is
**A faculty is a lasting power of Claude's, like sight or judgment, that you call by name.** It is made of flows and hives, keeps its own memory, is judged by something outside itself, and gets better with use. A mind has a faculty of reason. A faculty is also the people who hold that knowledge. Both fit.

## Why the other words don't fit
| Word | What it covers | What it misses |
|---|---|---|
| workflow | steps in order, with an end | a faculty is there before and after the job, and changes itself |
| context interface | how things get in and out of Claude's view | a faculty has one (the cards on its board), but it also acts |
| context ontology layer | which kinds of things exist and how they relate | a faculty has one too (spot, suspicion, case, cause, fix, cure), but knowing is not doing |
| agent | one worker with tools | a faculty is many workers, or one, or none until it is called |
| preset | a whole way of working for a session | a faculty can be called inside any preset |
So the two context words are **parts of** a faculty: its interface and its vocabulary.

## The five tests
Something is a faculty only if all five hold. Otherwise it is a flow, a skill or a stack, and that is no shame.
1. **It remembers.** What it learned last time changes what it does next time.
2. **It has more than one way.** At least two flows, and something that chooses between them.
3. **It is judged from outside.** No part of it grades its own work.
4. **It evolves by score.** Parts come and go on results, never on charm.
5. **It can be called.** By you, by a session, by a hook, or by another faculty, in one line.

## The first two
| | Fixer | Thinker |
|---|---|---|
| Power | makes code true | sees what others don't |
| Call | `faculty fixer hunt`, or "fixer, hunt this" | `faculty thinker floor`, or "thinker, floor this" |
| Hives | Scouts, Breakers, Court, Doctors, Surgeons, Siege, Memory | Remainder, and the eight dream hives |
| Vocabulary | spot, suspicion, case, cause, fix, cure | round, find, trap, pile, groove |
| Remembers | cures, guards, what was never tried | grooves, ideas that lived, ideas that tied |
| Judge | code in a sealed room | a stranger with planted lies |
| State today | parts being built, plan coming | Remainder tested, dream hives first version |
They call each other: the fixer asks the thinker when it is stuck, and the thinker is attacked by the fixer.

## Shape in the toolkit
Following GithubMaster's own rule, `kind/family/family.variant`:
```
loadout/faculties/
  README.md            this page, shortened
  fixer/
    faculty.json       name, power, calls, hives, vocabulary, judge, memory place, state, score
    hives/  maps/  hooks/  flows/  presets/  stacks/
  thinker/
    faculty.json
    hives/remainder/  hives/dream/  hives/floor/ ...
```
- One command, `faculty`: with no name it lists what exists, with its state and last score. With a name it shows how to call it.
- A faculty ships **off**. Turning it on adds one line to the start of a session, no more.
- Memory lives in the project it works on, never in the public toolkit. Nothing from the user's private repositories goes in.
- A check in the commit gate refuses a faculty that fails one of the five tests or has no score.
- Blocks, flows, stackables, stacks and presets stay what they are. A faculty uses them and never copies one.

## Room for others later
A keeper (what to remember and forget), a judge (is this really done?), a scout (what already exists?), a teacher (make it plain). Each has to pass the five tests first.
