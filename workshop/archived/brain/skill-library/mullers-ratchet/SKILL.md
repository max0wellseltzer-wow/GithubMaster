---
name: mullers-ratchet
description: Muller's ratchet made runnable - a Wright-Fisher simulation showing asexual lineages irreversibly lose their least-loaded class (ratchet clicks) while recombination rebuilds it, and a practical tool for N copies or forks of a text file that measures each copy's defect load (a callable or a test command) and divergence from the base, flags a click when the best copy ever is gone, flags copies of copies past a generation-depth limit (telomere), and builds a hunk-by-hunk recombinant whose load can beat every single copy. Use this whenever Max has several drifting copies, forks or session versions of one file, asks which copy to keep, wants to combine the good parts of several versions, sees copies of copies degrading, or asks whether a lineage is accumulating defects. Pairs with diff-patch, cross-breed, polyploid, regen and red-queen.
---

# mullers-ratchet

Seed: **mutation x sex**. Muller 1964 ("The relation of recombination to mutational advance", *Mutation Research* 1) noticed the following. In a population that only copies itself, the least-loaded class (the genomes with the fewest harmful mutations) is small. Once drift loses it, nothing can rebuild it, so the minimum load ratchets up one **click** at a time. Haigh 1978 puts the least-loaded class at n0 = N·exp(-U/s) (from memory - verify against Haigh 1978, *Theor. Pop. Biol.* 14, and Jain 2008, *Genetics* 179, on the loss of the least-loaded class). When n0 is a handful, the ratchet clicks fast. **Recombination** stops it, because two parents loaded at different loci can produce an unloaded child. Copies of a file behave the same way. Every hand-copy, session fork or copy-of-a-copy picks up its own small defects, and no copy ever improves by being copied again. A recombinant that takes each hunk from whichever version is clean can carry fewer defects than any single copy.

## The tool (ships with this skill)

`muller.py` - pure stdlib, imports diff-patch's `diff`/`parse`, selftest 7/7 (under 2 s):

```
from muller import simulate, assess, recombine
simulate(N=150, U=0.2, s=0.05, generations=250, sex=False)   # min_load per generation, clicks, haigh_n0
a = assess(base, {"c1": t1, "c2": t2}, check, history=[0, 0], lineage={"c2": "c1"}, max_depth=3)
a["rows"] (load, divergence, depth, telomere_exhausted), a["click"], a["verdict"], a["history"]
r = recombine(base, copies, check)          # r["text"], r["load"], r["sources"] per block
python muller.py assess BASE C1 C2 --check "python run_tests.py {file}"
python muller.py recombine BASE C1 C2 --check "..." -o merged.txt
```

- `check` is either `text -> int` (the defect count) or a command template with `{file}`. For a command, the load is the number of stdout lines starting with `FAIL`, or 1 if the command exits non-zero with no FAIL lines.
- **Click.** The best load now is worse than the best in `history`: the least-loaded class is gone. Store `a["history"]` between runs.
- **Telomere.** `lineage` maps each copy to its parent. Copies more than `max_depth` generations from the base get flagged. Re-derive them from the base or a shallow copy instead of copying again.
- **Recombine.** Base regions where any copy differs are merged into blocks. The search starts from the lowest-load copy's version of every block, then greedily swaps in each alternative (another copy's version, or base) whenever the whole-text load drops. Cost is about blocks × versions × passes check calls.
- Selftest: asexual N=150, U=0.2, s=0.05 (n0 = 2.75) clicks 11 times to a minimum load of 11, while recombination holds the minimum at 0. Copies with loads 1, 1 and 3 recombine to load 0.

## Uses and limits

Use it for parallel session copies of one script, vendored forks, prompt or config variants, or a skill's repo copy against its global copy. Recombination is only as good as the check. Defects the check cannot see are carried silently, and two hunks that only work together can be split apart. Run the full tests on the recombinant before landing it. Blocks are base-coordinate regions, so copies that rewrote the same region in different ways compete as wholes and never interleave line by line. The simulation uses multiplicative fitness, Poisson mutation and free recombination. It reproduces the mechanism, not a calibrated biological rate.
