# nightshift

GHM night shift: a Claude Managed Agent (Claude Platform, billed to the API account) that makes one proven fix to
GithubMaster a run and opens it as a draft PR for Max, or opens nothing and says why. It runs in Anthropic's sandbox,
on a schedule or on demand, so it needs no PC switched on and no Claude Code session.

| File | Is |
|---|---|
| `system.md` | the agent's system prompt: the rules it works under |
| `task.md` | what each run does, step by step (sent as the outcome's description) |
| `rubric.md` | how a separate grader scores each run; the agent revises until it passes, at most 3 times |
| `ghpush.py` | runs in the sandbox: publishes the change as a draft PR through GitHub's REST API, only to a `nightshift/` branch |
| `nightshift.py` | runs on your computer as `ghm nightshift`: `setup`, `run`, `loop N`, `watch`, `status`, `schedule on/off` |

Each run: clone, list the night-shift PRs already open, run `verifyGHM.py`, pick one target (a failing proof, a mutant
survivor, an OPEN incident), fix it in at most 3 files, prove it with the same command before and after, run
`verifyGHM.py` again, open the draft PR, write `nightshift-report.md`. `nightshift.py` downloads that report to
`~/.ghm/nightshift/<session>/`.

Cost: a run has no spending cap, so a daily schedule costs whatever the runs use. To cap a run, set `BUDGET_CENTS` in
`nightshift.py` (300 is $3.00 at list price). `loop N --max-dollars D` starts no run once D is spent. After changing the cap
(or updating from a version that had one), run `ghm nightshift setup` again: the cap is stored on the deployment.

Safety: the sandbox's network reaches only GitHub and package registries. The GitHub token sits in Anthropic's vault
and is put into requests to api.github.com only, so code in the sandbox never sees it. Make the token for this one
repo, with Contents and Pull requests (read and write) and nothing else. `ghpush.py` refuses any branch outside
`nightshift/`; Max merges or closes each PR. Tool calls run without asking (nobody watches a scheduled run),
so the limits above are what holds the agent.

Change the prompt, task, rubric or helper: edit the file, then `ghm nightshift setup` again (it updates in place; the
IDs live in `~/.ghm/nightshift.json`). Stop it: `ghm nightshift schedule off`.

Start (on your computer, in a clone of GithubMaster, with uv installed):

    $env:ANTHROPIC_API_KEY = "<your key>"     # PowerShell; bash: export ANTHROPIC_API_KEY=...
    ghm nightshift setup                      # asks once for the GitHub token
    ghm nightshift run                        # one run, followed live
    ghm nightshift status

Without uv: `pip install anthropic`. `ghm nightshift` alone prints every command.
