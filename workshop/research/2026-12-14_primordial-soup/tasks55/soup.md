# Band: SOUP ENGINES (11 tasks, 2026-12-14)

1. **Self-fed history soup.** FOUND. `primordial.py run --seed 21 --feed primordial,matter,soup,hybrid,nursery`.
   The soup's own words are too rare in history to become atoms: only `msg~soup` exists, and it is neutral
   (future lift 0.83). The soup cannot yet predict its own repairs; it has five commits of life.
2. **Does streak>=2 evolve again?** DONE. Seeds 31, 41, 51 and the self-fed 21 boil on newer history
   (1422 commits): all four re-evolve `streak>=2`. 8 of 8 history soups now carry it.
3. **mizueth evolves twice more, exactly.** FOUND. Seeds 41 and 51 both birth `added>=4 & streak>=2` (the same
   DNA christens the same name): future 136 fires, 24 fixed, lift lower bound 8.14 in both.
4. **The housekeeping gene.** FOUND. Across 8 soups, `NOT since_fix>=40` sits in 29% of BORN heads but only 2 of
   the 40 top-5 heads; `streak>=2` sits in 11% of BORN heads and 27 of the 40 top-5 heads. One gene is
   everywhere and decides nothing; the other is rare and decides the winners.
5. **Census entropy per generation.** DONE. matter.py logs Shannon bits of the operator census
   (log2 22 = 4.46 is all operators equal). Seed 13 plain: 3.87 to 3.95. The per-operator cap holds diversity.
6. **Kill-count table per generation (Max's idea).** DONE. matter.py logs `killed` per generation; the selftest
   checks the generations add up to the run's deaths.
7. **Per-seed nursery.** DONE. `nursery/seed-<N>/`; seed 7's cited children stay at `nursery/*.md`.
8. **Stammer index (a stuttering name as an inbreeding alarm).** FOUND, weak. Seed 7: 15 stammering names,
   40% single-root (selfed) against 21% for the rest. Seed 11 (hybrid): 36% against 28%. Same direction,
   small n: an alarm worth a glance, not a measure.
9. **Cut-off organ.** FOUND, a danger. Only 3 of 160 seed-11 survivors have a cut-off parent, but hybrid seed 14
   has 33% single-root survivors against 14% in plain seed 13: a cut-off carries its parent's roots, so mating
   with it is selfing by construction.
10. **Plain soup stagnates.** FOUND. Seed 13 plain: best fitness 0.393 from generation 1 to 12, never beaten.
    Hybrid seed 14 broke its ceiling at generation 10 (0.414) with higher mean novelty (0.576 vs 0.537).
    One seed each: a lead, not a proof. REFUTED by the correctness judge (`../judging/kill-correctness.md`): plain
    matter-1 also broke its ceiling; the hybrid's record is a one-step inversion of CONSTITUTION.md available from
    generation 1 and owes nothing to the hybrid organs; the hybrid's fitness carries an antibody penalty, so its
    "best" is on another scale.
11. **Pantry count bug.** FIXED. The pot shared the pantry list, so cut-offs inflated the reported food size
    (`food` 724 = `food_end` 724 in seed 11; true pantry 664). The pot now copies the list.

Also in this band: `watch.churn` gained the re-edited section (the soup's streak gene, shipped as a tool), and
`wonders.py` now reuses `matter.ncd` instead of its own formula (the island check found the second copy).
