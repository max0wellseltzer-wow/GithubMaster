# 22-bench: the benches behind ticket 22's waves 7 to 9

Copied from the session scratchpad so the numbers in `../22-the-great-loadout.md` can be traced. Every script calls
the real `claude` (it costs money). Paths inside point at `/home/user/GithubMaster` and at the scratchpad they ran in.

**To race setups on a job today, use `workshop/bench/jobGHM.py`** (it grew out of `wave8-long/`). Its jobs, graders
and the tally job's reference answer are in `workshop/bench/jobs/`. The folders here are the record of how each
wave ran.

| folder | what it measured | how it ran |
|---|---|---|
| `wave7-short/` | 46 headless stacks on 5 short tasks (cost, right answers). `ARMS` in `bench.py` holds every stack; the 5 that won are `leanp --stacks` | `python bench.py`, then `python score.py` |
| `wave8-start/` | what a session sends before any work. `start.py`: start size under 3 skill settings. `logproxy.py`: a local proxy that saves each request body | `python logproxy.py 8765 <dir>`, then run claude with `ANTHROPIC_BASE_URL=http://127.0.0.1:8765` |
| `wave8-long/` | one real 8-message job (build `budget.tally`), graded by 12 hidden tests (now `jobs/tally/hidden.py`) | `python stream.py 3 asis,leanp` (one process per chat). `HEAVY=1` adds 4 big-output messages |

Rules learned (do not repeat the mistakes):
- Run long jobs as one process per chat (`stream.py`, now jobGHM), not per-message `--resume` (`long.py`): that
  reruns start hooks every message and made hooks look 31% dearer.
- Run starts one after another when cache matters: 8 identical starts at once hide cache reuse.
- `GHM_HANDOFF_WAIT=5` in the environment, or idle_handoff can hang a headless run.
- Sessions must work in a worktree: the layout guard refuses edits in a main folder.
- Never commit a job's answer as `.py`: the duplicate check sees each session's new file as its twin and the Stop
  gate sends the session back 8 times a message (it nearly tripled 5 of 12 chats on 2026-12-03). The tally
  reference answer is kept as `.txt`.
- Do not commit to the repo a bench is cloning while it runs: later rounds get a different repo.
