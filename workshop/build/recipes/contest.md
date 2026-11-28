# Recipe: a contest of many presets

**Use it:** you do not know which arrangement saves most, and one experiment per idea is too slow.
**Why:** Max, 2026-11-24: "build literally 20 distinct unique, completely uniquely arranged-fitted stacks ... all
designed as experiments in a contest". Each entry answers ONE question, so a result means something.

## Steps

1. One preset per entry: `makeGHM.py preset race-<name> "<the one question it answers>" --family race`.
   Most entries hold one change against a reference (`--from lean-long`, then change one thing).
2. A table in the ticket: entry, the one question, what is in it. Plus references: `bare` and the current best.
3. Write the rules of a round BEFORE any run: same sheet, same model, how many runs, what counts as RIGHT.
4. Run rounds with the bench (recipe bench-arms.md). Log each round's table in the ticket, newest last.
5. Winners go to `use/` (`makeGHM.py steps promote`); losers stay in `experiments/` as the record.

## Real example

`workshop/vaults/wayfinder/first-whole-preset/17-the-contest.md` and `loadout/presets/experiments/race/`.
