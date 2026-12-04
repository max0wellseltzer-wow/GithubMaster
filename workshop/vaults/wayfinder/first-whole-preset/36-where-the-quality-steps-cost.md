type: research
status: open

## Question

sure-quality (lean-long + quality steps) scored the same as lean-long on every exam of 2026-11-30 and cost more.
Where does the extra go, and why is x-apex cheapest?

## Method, 2026-12-04

Rows of 2026-11-30 in `workshop/bench/usage.txt` (hard2, headroom, wide; sonnet and haiku), summed per exam, model
and arm, divided by runs (a run = rows sharing a start minute). No session started.

## Per run

| exam | model | arm | runs | $ | cache read k | cache write k | out k | turns | tool calls |
|---|---|---|---|---|---|---|---|---|---|
| hard2 | sonnet | lean-long | 1 | 0.24 | 466 | 24 | 9.8 | 17 | 11 |
| hard2 | sonnet | sure-quality | 1 | 0.31 | 778 | 27 | 12.0 | 25 | 19 |
| hard2 | sonnet | x-apex | 1 | 0.30 | 568 | 45 | 12.6 | 45 | 39 |
| hard2 | sonnet | bare | 1 | 0.39 | 733 | 55 | 10.1 | 17 | 11 |
| hard2 | haiku | lean-long | 2 | 0.04 | 1263 | 60 | 33.8 | 55 | 48 |
| hard2 | haiku | sure-quality | 2 | 0.05 | 1464 | 87 | 40.8 | 61 | 54 |
| hard2 | haiku | x-apex | 2 | 0.02 | 853 | 47 | 21.0 | 42 | 36 |
| hard2 | haiku | bare | 1 | 0.13 | 3845 | 189 | 97.5 | 118 | 102 |
| headroom | sonnet | lean-long | 1 | 0.76 | 1255 | 73 | 34.1 | 32 | 25 |
| headroom | sonnet | sure-quality | 2 | 0.83 | 1405 | 83 | 34.6 | 36 | 29 |
| headroom | sonnet | x-apex | 3 | 0.44 | 975 | 44 | 23.6 | 30 | 24 |
| headroom | sonnet | bare | 2 | 1.14 | 2114 | 114 | 46.9 | 42 | 34 |
| wide | sonnet | lean-long | 1 | 0.28 | 651 | 33 | 7.9 | 20 | 19 |
| wide | sonnet | sure-quality | 3 | 0.37 | 988 | 40 | 11.3 | 28 | 27 |
| wide | sonnet | x-apex | 1 | 0.16 | 225 | 28 | 6.4 | 19 | 18 |

(The haiku $ column is the bench's list price and looks low for the token counts; compare haiku arms by tokens.)

## What it shows

1. **Cache reads are the bulk, and they follow turns.** Every turn re-reads the whole context. Cost tracks turns x
   context size much more than output.
2. **sure-quality's extra is extra turns.** Over lean-long: hard2 sonnet +8 turns, +8 tool calls; wide +8 turns;
   headroom +4. That matches step 8 ("Before End: check every asked item by file:line or a command run after the
   last edit"): the session re-runs checks before it ends. On exams every arm already passes, so the checks find
   nothing and are pure cost. Whether they pay on a task where a miss is likely is the open question, and the
   only exam that could answer it is one some arm fails (`mystery-task/`, if it separates).
3. **x-apex is cheap mostly by a smaller context, not fewer turns.** Against lean-long it read 22-65% fewer cache
   tokens in 3 of 4 cells (headroom sonnet -22%, wide -65%, hard2 haiku -32%) with about as many turns (headroom
   30 vs 32). The exception: hard2 sonnet, where it took 45 turns to lean-long's 17, read 22% more and cost $0.30
   to $0.24. Its levers (14 tools denied, no Explore/Plan agents, Skill denied, effort low) shrink what every turn
   re-reads; effort low may also be why it sometimes takes more, smaller turns.
4. **bare is the most expensive in every cell it ran**, so every preset earns its keep on cost; none has yet shown a
   rightness gain over bare, because bare was never wrong.

## So

- Cheap upgrade for the default: x-apex's context levers (smaller start) are independent of sure-quality's steps
  and could stack: the steps cost turns, the levers cut what a turn costs.
- Keep step 8 only if a separating exam shows it catches misses.

## Not checked

- **The default has changed since these runs.** On master of 2026-12-04, sure-quality (and its twin lean-long) carry
  about 22 more pieces than the 18 these rows ran with (memory.*, claims.*, review.diff, deep.check, caveman.steps and
  others). Every number above is for the 2026-11-30 preset, not today's.

- Haiku list prices in the bench (column looks low).
- One run per cell in several rows: weak evidence.
