# Bred contenders (2026-12-31): soup-predicted, not benched

Five presets here came from a multi-generation evolve run of `workshop/bench/soupGHM.py` (whole bench plus one soup
per exam family, 4 generations, stopped after 2 without gain). Every number below is the soup's prediction from the
bench's own rows. None has been benched as a whole, none is crowned, and no default points at any of them.
Max ordered more contenders before the full proving run (2026-12-31); these are that run's input.

| preset | bred as | fit | cost x bare | RIGHT pts |
|---|---|---|---|---|
| `evo-g2` | whole bench, gen 2 champion (island-9) | +1.645 | 0.57 | +17.6 |
| `evo-g1` | whole bench, gen 1, 3, 4 champion (same genes) | +1.075 | 0.67 | +14.7 |
| `evo-compact` | compact exams: same genes as `cx-keep` | +1.859 | 0.72 | +20.0 |
| `evo-long-cloud` | long-cloud exam | +1.765 | 0.80 | +20.0 |
| `evo-recall` | recall exam: same genes as `lever-effort-low` | +0.668 | 0.38 | +11.3 |

- hard, headroom and wide: the specialist soup picked `x-apex` (in `experiments/x/`) unchanged, so no new file.
- compact and recall: not new contenders. The compact soup picked `cx-keep` (in `experiments/cx/`) unchanged and the
  recall soup picked `lever-effort-low` (in `experiments/lever/`) unchanged (gene distance 0), as the x-apex line
  above. Prove them with `--arm cx-keep` and `--arm lever-effort-low`, which already have bench rows. `evo-compact`
  and `evo-recall` stay only because deleting a name under loadout/ needs Max's yes in config/renames.txt; their
  pieces, settings and env now match those presets exactly. Their numbers are the soup re-pricing those presets.
- Piece arguments are not genes: `soupGHM.genes_of` keeps only each piece's name, and `--write` puts back each
  piece's most common argument form across all presets. So an `evo-*` file's arguments may differ from what the
  island arms ran (bare `plugins.lean` leaves caveman and context7 on, about 8% more cost in ticket 20; `skills.lang`
  in `evo-g2` too), while its numbers come from rows run with other arguments. Check the pieces before the numbers.
- The `Skills:` workflow line (`python3 brain/...`) is inherited unchanged from the source presets; on Max's PC it is
  `python C:/brain/...`.
- memory and reader: no breedable rows (memory's champion scored +0.000 with no genes; reader gave no table). None kept.
- The run's other leaderboard rows (island-2, island-7, island-12, island-1, island-10, island-6, island-16 of
  later generations) were never written as presets: `soup --write` saves only the contest winner, and the island
  genomes cannot be rebuilt exactly (set order follows Python's hash seed).

How far to trust it: the soup's own check (each exam left out in turn) said cost predictions beat guessing on 9 of
11 unseen exams, but RIGHT predictions did worse than guessing on 8 of 10. Read the cost column as a lead and the
RIGHT column as unproven. Bench before crowning: `benchGHM.py --exam <sheet> --arm evo-g2 --arm x-apex`.
