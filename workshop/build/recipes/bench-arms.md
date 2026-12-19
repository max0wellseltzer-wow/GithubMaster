# Recipe: measure with bench arms

**Use it:** before you say a piece, stack or preset SAVES anything. Before a preset moves to `use/`.
**Why:** "Proof: measured numbers, Max's judgment, and code output together" (first-whole-preset/MAP.md).
Variance is large: lean-long's long-task cost was $0.211 in one run and $0.545 in another (perm handoffs,
2026-11-23_1108). One run proves nothing.

## Steps

1. Pick or write a question sheet (`*-exam.toml`: questions the code can check). Real ones:
   `workshop/vaults/wayfinder/first-whole-preset/recall-exam.toml`, `long-task/long-exam.toml`,
   `long-task/resume-exam.toml`. How they were chosen: tickets `03-the-task-set.md`, `06-measuring-harness.md`.
2. Run arms against bare on the same sheet and model:
   `python -B workshop/bench/benchGHM.py --exam <repo> --questions <FILE> --arm bare --arm <preset>`
   An arm `<preset>~<piece>` is the preset WITHOUT that piece (leave-one-out).
   Rows land in `workshop/bench/usage.txt` (never edit it by hand).
3. Rank: `python -B workshop/bench/armsGHM.py <sheet>`. An arm wins only if EVERY run was RIGHT;
   a cheap WRONG run is a loss, never a saving.
4. What each piece is worth inside its preset: `benchGHM.py --rent`.
5. Run each arm more than once before cutting anything.
6. Write the numbers where they are used: the preset's `measured`, the piece's docstring.

## Related

- A default in GithubMaster itself needs a receipt: `python -B loadout/blessGHM.py`.
- Changing a piece after a result: recipe bet-then-settle.md.
- Many arms at once: recipe contest.md.
