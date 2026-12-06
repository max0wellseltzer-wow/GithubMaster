# Recipe: build many candidates in waves of cards

**Use it:** you have dozens of ideas (savers, guards, tools) and cannot build them all at once.
**Why:** ticket 19 turned 100 candidate stackables into one card each, built ten at a time; each wave was proven
or cut before the next, so no wave built on an unproven one.

## Steps

1. A `spec` ticket: `makeGHM.py ticket <map> <slug> "<what the cards are for>" --type spec`.
2. One card per candidate, same fields every time: name (`<family>.<name>`), wave, the one question it answers,
   what it hooks or runs, cost per session, what finding it rests on, and its kill test WRITTEN BEFORE any test.
3. Build wave 1 (ten cards) with `makeGHM.py piece ...` for each. Prove each (selftest, bench pair).
4. Cut what fails its kill test. Write the cut and why on its card. Then the next wave.

## Real example

`workshop/vaults/wayfinder/first-whole-preset/19-the-hundred-cards.md` and `22-cards/`.

Many cards bred from pieces, built by several builders at once: `breed-to-build.md` and `../breedGHM.py`.
