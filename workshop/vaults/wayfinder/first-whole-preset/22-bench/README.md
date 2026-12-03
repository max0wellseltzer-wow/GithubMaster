# 22-bench: the benches behind ticket 22's waves 7 to 9

Copied from the session scratchpad so the numbers in `../22-the-great-loadout.md` can be run again.
Every script calls the real `claude` (it costs money). Paths inside point at `/home/user/GithubMaster`.

| folder | what it measures | run it |
|---|---|---|
| `wave7-short/` | 46 headless stacks on 5 short tasks (cost, right answers). `ARMS` in `bench.py` holds every stack | `python bench.py`, then `python score.py` |
| `wave8-start/` | what a session sends before any work. `start.py`: start size under 3 skill settings. `logproxy.py`: a local proxy that saves each request body | `python logproxy.py 8765 <dir>`, then run claude with `ANTHROPIC_BASE_URL=http://127.0.0.1:8765` |
| `wave8-long/` | one real 8-message job (build `budget.tally`), graded by 12 hidden tests | `python stream.py 3 asis,leanp` (one process per chat, like a real chat). `HEAVY=1` adds 4 big-output messages. `RUNDIR=<dir>` picks where rows go |

Rules learned (do not repeat the mistakes):
- Run long jobs with `stream.py`, not `long.py`. `long.py` resumes per message, so start hooks run again every message and look costly.
- Run starts one after another when cache matters: 8 identical starts at once hide cache reuse.
- `GHM_HANDOFF_WAIT=5` in the environment, or idle_handoff can hang a headless run.
- Sessions must work in a worktree (`clone()` makes one): the layout guard refuses edits in a main folder.
- `wave8-long/ref/` is a passing answer to the long job (12/12), to check `hidden.py` itself. Its files end in `.txt` on purpose: as `.py` the duplicate check sees a session's new `tally.py` as a twin of it, and the Stop gate sends the session back 8 times a message (it nearly tripled 5 of 12 chats on 2026-12-03). Rename to `.py` in a temp copy to use it.
