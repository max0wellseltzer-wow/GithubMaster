# Recipe: breed cards from pieces, then build them in batches

**Use it:** you want many new pieces at once: breed candidate cards from pieces that exist, then have several
builder sessions turn the cards into pieces, and prove every one before it is committed.
**Why:** on 2026-11-30 one session bred 280 cards (waves 11-38, survival 47-56% after each wave's cull) and built
120 as pieces with ten builders. Every step was done by hand: a shell loop for the unbuilt cards, batches cut by
hand, a brief written from scratch, a dozen commands to check each builder. The same mistakes came back each batch:
a TODO left in a docstring, an install.py that needed a second argument, a selftest written inline under
`__main__` (the gate only runs files with `def selftest(`, so it never ran). `breedGHM.py` does those steps.

## Steps

1. **Pick parents.** `python -B workshop/build/breedGHM.py crosses --suggest 10`: the crosses bred or culled so far,
   and untried crosses of two families in one group, on the parents bred least.
2. **Breed a wave of cards** (by hand; a model cannot be replaced here). In
   `workshop/vaults/wayfinder/first-whole-preset/cards/wave-<NN>.md`, ten cards under `### NNN \`family.name\``, each
   with the fields of `waves-of-cards.md` plus `- bred: \`a\` x \`b\`, <operator>` (crossover, graft, heterosis,
   mutation, cofix). Then a table `## Culled in wave NN`: every candidate cut, its parents, and why (sterile,
   depression, mimicry, duplicate of X, not buildable).
3. **See what is left.** `python -B workshop/build/breedGHM.py todo`: each card with no piece, and its folder (`?`
   for a new family).
4. **Cut batches.** `python -B workshop/build/breedGHM.py batch --size 10`: writes `.git/breed/batch_NN.txt`, the
   builder brief `BRIEF.md` (from `templates/builder.md.tmpl`, with today's family table) and `PROMPTS.md`, one
   prompt a builder. It refuses while old batch files are there.
5. **Run builders**, one git worktree each (`git worktree add ../b-NN -b build-NN`), one prompt of `PROMPTS.md`
   each. Builders in the main folder block each other's gate.
6. **Prove them.** After merging the builders' branches: `python -B workshop/build/breedGHM.py check`: every piece
   added since origin/master has no TODO, every `selftest()` passes, `install.py <repo>` works alone, and a file
   names its card. Fix each FAILED line.
7. **Map and commit.** `python -B workshop/bench/benchGHM.py --map`, then commit (the gate runs).

## Real example

The bred cards: `workshop/vaults/wayfinder/first-whole-preset/cards/wave-11.md` to `wave-38.md`, indexed in
`19-the-hundred-cards.md`. The first `check` run, on the 115 pieces of cards 023-150, found `trim.rare`'s selftest
written inline, so the gate had never run it.
