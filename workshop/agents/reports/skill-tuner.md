# skill-tuner report

**The work is done but NOT committed, pushed or in a PR.** `git commit` was refused: "Claude Code is running in don't
ask mode". `.claude/settings.json` lists `git commit*` and `git push*` under "ask", and nobody can answer an ask here.
I did not retry or take another route. The changes are saved as `skill-tuner.patch` in the run's artifact
`agent-skill-tuner` (kept 30 days, per `.github/workflows/agents.yml`). Base commit: f81a7fb2e.

## Targets (measured on the uncommitted worktree)

| Target | Before | Now | Goal |
|---|---|---|---|
| skills.over_cap | 285 | 0 | 57 or fewer |
| skills.no_trigger | 15 | 0 | 0 |
| finder.held_miss | 38 | 38 | 38 or fewer |
| verify.failed | 0 | 0 | 0 |

- "Before" is from the launch message. "Now" is from `python -B workshop/agents/agentsGHM.py check skill-tuner`: DONE.
- `python -B workshop/bench/verifyGHM.py`: VERIFY OK (8 proofs).
- `python -B loadout/hearGHM.py --exam`: tune 93 of 110, held 32 of 70, the same as before the first edit.
- `python -B loadout/skillsGHM.py check`: ok (309 skills).
- `git diff --shortstat`: 299 files changed, 1330 insertions, 312 deletions.

## What changed

- 298 descriptions rewritten to fit 250 bytes, each with a trigger.
- For GHM's own skills under `loadout/` whose old text was over 250 bytes, the full old text is kept in a `## When`
  section at the end of the body. `.claude/agents/ghm-steward.md` got the same.
- `.claude/skills/` and `apps/` plugin skills: only the description changed, as instructed. Their old long text is
  therefore only in git history.
- One fix outside the descriptions, `loadout/kits/reflex/moments/moments.base/install.py`. Its build counted the
  machine's own `~/.claude/projects`. On this runner that made the gate fail
  (`MOMENTS FAILED: moments.json is not what the rows and the pieces say`), and running `build` would have written
  this machine's commands into `moments.json`. The installers now get an empty home.

## PRs opened

None (see the top).

## Left, and what moves each

- Commit, push and draft PR: apply the patch in a session that may commit (menu item 1).
- Agents cannot commit: menu item 2. Any agent launched this way that has to open a PR should hit the same refusal. I
  saw it only in this run.

## Decision menu

1. **Get this work into a PR.** Download the artifact `agent-skill-tuner`, then paste the reply line below into a
   Claude session on your PC. NOW. Default: do it.
2. **Let agents commit and push.** The "ask" rules for git commit and push turn into refusals under don't-ask mode.
   You would choose how `workshop/agents/agentsGHM.py` allows them for agent branches. LATER, before the next agent
   run that needs a PR. Default: allow them for `agents/*` branches only.

Reply line: `Apply skill-tuner.patch on a new branch agents/skill-tuner-apply from f81a7fb2e, run python -B workshop/bench/verifyGHM.py, commit, push and open a draft PR.`

## Also noticed

RTK and graphify are not installed on this runner (session-start notice).
