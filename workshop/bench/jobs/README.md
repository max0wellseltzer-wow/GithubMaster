# jobs/ — real jobs to race setups on (jobGHM.py)

One folder = one job: `job.toml` (the messages, the arms) + a grader (`check.py` or `hidden.py`) + `ref/` (the right
answer, every file as `.txt`: an answer committed as `.py` trips the duplicate check and wrecks the race).

## The loop (each step one command, run from the GithubMaster folder)
1. Make a job: `python3 -B workshop/bench/jobGHM.py new <name>`
   or from a real session: `python3 -B workshop/bench/jobGHM.py from <transcript.jsonl> <name> --first 8`
2. Fill in `job.toml` (messages; `setup` commands run first; arms: `preset`, `kits` (any piece: `checks/gate/gate.still`), `drop`, `settings`, `env`, `append`, `flags`, `leanp`, `prefix`, `join`) and the grader.
3. Prove the grader: `python3 -B workshop/bench/jobGHM.py proof <name>` (untouched repo fails, `ref/` passes).
4. Race: `python3 -B workshop/bench/jobGHM.py run <name> --runs 3` (rows in `scratch/jobs/<name>/`).
5. Read: `python3 -B workshop/bench/jobGHM.py score <name> --why`. Verdict column: SAVES / COSTS / OPEN / WRONG;
   `--why` prices each run's transcript (`../price.py`, Claude Code's own price table): requests, largest prompt,
   the share paid over a long-prompt line (haiku: 5x past 100,000), what the transcript does not hold (compactions).
6. SAVES: write the table in the ticket, put the kit in a preset (ask Max before changing a default).

## The jobs here
| job | what it tests | grader |
|---|---|---|
| tally | a long build job, 8 messages (wave 8) | hidden.py, 12 tests |
| rename | one rename across the repo: the end-of-turn gate's case | check.py, 4 tests |
| compact | 16 messages, 8 heavy, window 100,000 (Claude Code's floor): compact_keep's case | hidden.py of tally |
| gatefire | setup breaks a selftest first (not the session's own change), so the gate fires | check.py, 3 tests |
| gateown | the job's own edit breaks a selftest it does not name: the gate's real case | check.py, 3 tests |
| idle | a 65-minute pause: the handoff forced under its floor (~25k): +74% | hidden.py of tally |
| idlebig | compact's messages, sonnet, pause at ~118k: idle_handoff's real case (`--model sonnet`): handoff -30%, SAVES (a cold resume rewrites ~115k; the note starts at 16k) | hidden.py of tally |
| route | one message with every step: running it through leanp | hidden.py of tally |

`grade.py`: the graders' helper (check, done). `selftests.py`: the floor grader (every selftest still passes).
