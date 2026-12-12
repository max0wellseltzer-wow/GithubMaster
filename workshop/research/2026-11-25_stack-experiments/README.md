# Stack experiments, 2026-11-25

Question: GithubMaster's best preset (`lean-long`) still spends too much. Which more harness settings, prompts and
files, alone or stacked, cut the cost further without losing right answers?

| File | Holds |
|---|---|
| `run.py` | the driver: every arm, the copies, the runs, the grading, the report |
| `results.jsonl` | one line per session run (appended by `run.py go`) |
| `RESULTS.md` | the tables, made by `python run.py report` (generated; do not edit) |
| `FINDINGS.md` | what the numbers mean and what to build from them |

## How to run

From this folder:

1. `python run.py arms` — list every arm.
2. `python run.py go --reps 3` — every arm on the recall questions, haiku. Add `--arms a,b` for some, `--model sonnet`,
   `--tasks rent` for the edit task (one change in `benchGHM.py`, graded by a hidden test).
3. `python run.py report` — writes `RESULTS.md`.

## The ruler

- Questions: `workshop/vaults/wayfinder/first-whole-preset/recall-exam.toml` (5 where-is / how-many questions) and
  `read-task/read-exam.toml` (one real edit). Each graded by its own key command in the copy after the session.
- Each arm gets a fresh copy of the repo without `.git`, without the answer-key folder and without this folder.
- Sessions run `claude -p ... --setting-sources project`, like the bench's exam.
- Cost: `total_cost_usd` (list price). Also units: input 1, cache read 0.1, cache write 5m 1.25, 1h 2, output 5.
