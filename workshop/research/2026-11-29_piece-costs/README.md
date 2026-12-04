# Which pieces cost the most: a look at every bench row so far (2026-11-29)

What this page holds: for each piece, how much a right answer costs in presets that have it, against presets that
do not. Made from rows already in `workshop/bench/usage.txt` (no new sessions, no model cost).

## How

1. Every usage.txt row with an arm and a verdict (RIGHT or WRONG), grouped by (sheet, model, arm); a row counts once.
2. Cost per right = the group's cost / its RIGHT answers (the score of `../2026-11-28_cost-per-right/README.md`).
3. Ratio = an arm's cost per right / bare's, in the same sheet and model. Lower is better; 0.50 = half of bare's.
4. An arm's ratio is the median over its groups. 99 arms have one; 85 of them have a preset file to read pieces from.
5. For each piece in at least 3 arms and missing from at least 3: median ratio of arms with it, against without it.

## Results

Dearest first (diff > 0: arms with the piece pay more per right answer):

| piece | arms with it | ratio with | ratio without | diff |
|---|---|---|---|---|
| plugins.on caveman@caveman + context7 | 8 | 0.85 | 0.45 | +0.40 |
| compact.indra | 8 | 0.55 | 0.48 | +0.08 |
| subagents.lean | 3 | 0.52 | 0.48 | +0.04 |
| run.lean | 5 | 0.52 | 0.48 | +0.04 |
| plugins.lean (5 plugins off) | 5 | 0.52 | 0.48 | +0.04 |
| tools.core | 6 | 0.51 | 0.48 | +0.03 |

Cheapest (diff < 0: arms with the piece pay less):

| piece | arms with it | ratio with | ratio without | diff |
|---|---|---|---|---|
| tools.lean | 75 | 0.45 | 0.68 | -0.23 |
| skills.lang (sutra, longrun, ops-lean, indra) | 4 | 0.36 | 0.49 | -0.14 |
| compact.base | 61 | 0.43 | 0.55 | -0.12 |
| subagents.base | 60 | 0.42 | 0.54 | -0.12 |
| fractal.herdr | 7 | 0.39 | 0.50 | -0.11 |
| packet.state | 64 | 0.44 | 0.54 | -0.10 |
| fractal.rules | 64 | 0.45 | 0.54 | -0.09 |
| graphify.base | 64 | 0.45 | 0.54 | -0.09 |

## What it means (and does not)

1. Turning caveman and context7 plugins on is the dearest thing seen: right answers cost nearly double. This agrees
   with the reply-style bench (`../2026-11-29_reply-styles/README.md`).
2. lean-long holds compact.indra, subagents.lean, run.lean, plugins.lean and tools.core: each shows a small extra
   cost (+0.03 to +0.08). These are hints, not proof: the arms that hold them differ in other pieces too, and few
   arms (3 to 8) hold them.
3. The best test of a hint: lean-long against lean-long without that one piece, same sheet and model, 6+ sessions.
   compact.indra (+0.08) is the first to test. That costs money; nothing is changed until it is run.
4. tools.lean, compact.base, subagents.base, packet.state, fractal.rules and graphify.base go with cheaper right
   answers; lean-long has all of them.

To update this page on a newer usage.txt (no model cost; on 2026-12-04 compact.indra read +0.05, 11 arms):

```bash
python -B workshop/research/2026-11-29_piece-costs/piece_costs.py
```
