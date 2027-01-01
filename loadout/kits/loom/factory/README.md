# The factory: tickets in, proved pull requests out, nothing hosted

Label a GitHub issue `factory` and run `factory.py tick`. A worker picks it up in its own throwaway clone, fixes it, the repo's own checks
prove the change, a pull request opens, red checks send it back, and you are asked on the issue when something is
unclear. Nothing of the factory runs between events, so a job waiting on you costs nothing.

## Set it up (once per repo)

1. In a terminal: `ghm apply <your repo folder> factory`. It ends with `STACK OK factory`.
2. Open `<repo>/.claude/factory.json` and name your checks, for example `"checks": {"tests": "npm test"}`.
   Check: `python .claude/hooks/factory_recipe.py prove` runs them and prints a table; every row must say `passed`.
3. Run it where Claude Code is signed in (your PC, or a cloud session): `python .claude/hooks/factory.py tick`
   (or `ghm factory tick`) looks at every job once and does the runs that are due, here. Run it again whenever you
   want the line to move: after labelling an issue, after answering a question. Nothing runs it on a clock.
   (Until 2026-12-31 a GitHub Actions workflow woke it on GitHub's machines. Actions starts no
   job on Max's account any more, so that piece is gone.)

Check it worked: open an issue, add the label `factory`, run `tick`. A comment titled "Factory ledger" appears on the
issue and the label `factory:working` is added.

## Use it

| You do | The factory does |
|---|---|
| Label an issue `factory` | queues it, runs it, opens a PR that says `Refs #N` with the proof |
| Get a question on the issue (label `factory:needs-you`) | waits, at no cost. Your next comment is the answer |
| Comment while it works | hands your words to the next run as a steer |
| `/factory stop` | stops the job |
| `/factory retry` | gives it its runs again |
| `/factory take` | hands the branch to you; `/factory back` returns it |
| `ghm factory board` | every job on one screen: stage, runs, dollars, what is next |
| `ghm factory mirror` | what all its jobs cost, open and closed, and which faults repeat; `--file` makes the costliest repeated one its next ticket |
| `ghm factory wonder` | what the repo's own text admits nobody knows yet, the most interesting first; `--file` makes the top one a ticket whose result is an experiment |
| `ghm factory add "<title>"` | files a ticket from a terminal; `ghm factory say N "<text>"` answers job N |

It merges on its own only after you set `"merge": {"auto": "low"}` in the recipe, and then only a change that is
proved at the PR's exact commit, green, small, and outside every high-risk path. Everything else waits for you.
After a merge it looks at the default branch's checks, where a repo has CI of its own; a red one is reverted by a pull
request, and a check that did not run there (cancelled, never given a runner) is not green. GitHub Actions starts
nothing on Max's account (2026-12-31), so with no check on main the factory's own proof counts only when main holds
exactly the files it proved; else you are told to run `factory_recipe.py prove` on main, and the ticket stays open.
Nothing in the factory starts a workflow.

Try it with no GitHub at all: `ghm factory --hub <an empty folder> add "a title"`, then the same command with
`tick` in place of `add "a title"`. A folder has no pull requests: a proved change is pushed to `origin` as its own
branch, the job waits at `needs-you` with the branch, its commit and its risk, and merging is yours. After that
`say N "/factory stop"` closes the job; any other `say N "<text>"` sends it back for another run. `ghm factory` alone prints every word it knows.

## What each part is

| Part of a hosted factory | Here | Piece |
|---|---|---|
| Queue, event store, dashboard | the issue, one ledger comment on it, a `factory:<stage>` label | `factory.line` |
| Reconciler | `factory.py plan`: every decision is folded from the ledger | `factory.line` |
| Recipe: setup, checks, risk | `.claude/factory.json`, plus the gate in `.claude/ship.json` | `factory.recipe` |
| Sandbox and agent | `ghm away`: a clone that cannot push, capped in minutes (dollars, tokens and plan share only when the recipe says so) | `factory.work` |
| PR, CI loop, merge, revert | `ship.py` and code that reads the checks | `factory.land` |
| Learning from past jobs | `factory.py mirror`: every ledger folded, the costliest repeated fault filed as one ticket | `factory.mirror` |
| Curiosity | `factory.py wonder`: every "not measured" in the repo's text, ranked, the top one filed as an experiment | `factory.wonder` |
| Webhooks, workflows, cron | `factory.py tick`, run by you or a session (no GitHub Actions since 2026-12-31) | `factory.line` |

## Not proved yet, and not built

- Proved with the real worker (2026-12-24, a small Python repo, tickets in a folder, a local origin): a vague ticket
  was asked about in 3 s for $0.00 and, after the owner's answer, done in 27 s for $0.23; a clear ticket was done in
  16 s for $0.15. Both came back proved, graded low and pushed. That try found four faults, all fixed: a workspace
  that asks before `git commit` left the work uncommitted (code now commits what a run leaves), `say` did not speak
  as the owner in a folder, the workflow file changed with the recipe's minutes, and the doctor called `ship.py`
  missing.
- Proved on the real GitHub (2026-12-25, this repo, issue 576 to pull request 577, run from a terminal with
  `ghm factory tick`): the issue, its ledger comment and stage labels, two questions put to the owner and answered
  on the issue, the branch pushed, the PR opened with its proof, the look at the PR's checks and the "Ready for you"
  comment. $1.84 for a one-sentence change, because that ticket found six more faults, all fixed: the run started
  from this machine's old local trunk and not origin's; a repo whose rules send a run into a second working folder
  (this one's layout guard) got its work left there, and the folder committed as a file; what the machine ignores
  locally was not ignored in the clone; a later run that changed nothing left its branch unproved; a check that
  flaps bought a paid run (a red check is now run once more, a red proof is run again before any worker, and such
  a change is graded high risk); and a cancelled check was counted as green, on the PR and on main after the merge.
  The owner merged 577; the factory recorded it and watched main.
- Not proved: the mirror on real ledgers. Its selftest runs on tickets in a folder, with a stand-in for GitHub's list.
- Not proved: a merge by the factory and the revert against the real GitHub. Their proof is each piece's
  `--selftest` with a stand-in GitHub.
- The worker holds the model token it runs on. It holds no token that can write to the repo.
- The checks run on the machine the worker ran on. The landing job trusts that result only for the job's own
  branch and the exact commit, and grades the risk again itself. With no CI on GitHub (no Actions), nothing
  else proves it: keep `merge.auto` at `never`.
- Tickets come from GitHub issues only (no Slack, no Linear). The worker is Claude Code only.
- A branch that conflicts with the default branch is handed to you, not mended.
