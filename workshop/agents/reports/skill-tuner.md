# skill-tuner, 2026-12-31

**Landed the same day**, by the session that looked at why the job had failed. What the page below calls uncommitted is in master, and the
gate passes: the moments selftest it names was mended in #664. The two `references/when.md` files were written again from the old descriptions.

The rest of this page is the agent's own, as it wrote it.

**Result: the descriptions are rewritten, but nothing is committed, pushed or in a PR, and the judge says NOT DONE.**

## Targets

"Before" is from the launch message. "Now" is from `python -B workshop/agents/agentsGHM.py check skill-tuner`.

| target | before | now | wanted |
|---|---|---|---|
| skills.over_cap | 285 | 0 | 57 or less |
| skills.no_trigger | 15 | 0 | 0 |
| finder.held_miss | 37 | 37 | 38 or less |
| verify.failed | 0 | 1 (`gate`) | 0 |

- `python -B loadout/skillsGHM.py check`: `check: ok (310 skills)`.
- `python -B loadout/hearGHM.py --exam`: tune 93 of 110 first, held 33 of 70 first, the same as the launch numbers (held was 32 at 7ee64536). I ran it once at the end, not every 40 skills, because the finder indexes commands and pieces, not skills.

### The one failing proof

- `python -B workshop/bench/verifyGHM.py` prints `VERIFY FAILED: gate`.
- The gate's line is `SELFTESTS FAILED (1 of 863): kits/reflex/moments/moments.base/install.py`, with `differs: .claude/hooks/antigram.json`.
- With an empty home folder, `HOME=/tmp/st/emptyhome python -B workshop/bench/verifyGHM.py` prints `VERIFY OK (8 proofs)`.
- Cause: that selftest rebuilds `antigram.json` partly from the machine's Claude transcripts, and this session's own commands changed the result. My edits did not.
- I did not run `install.py build`, which would have written this session's history into `moments.json`.
- Proposed fix (not mine to slip in here): have `moments.base/install.py` build with no transcripts, so the result is the same on every machine.

## What changed (in the worktree, uncommitted)

- 298 skill and agent descriptions now fit 250 bytes and carry a trigger.
- Where a description over 250 bytes was shortened outside `.claude/`, the old text is kept word for word in a `## When` section of the body.
- Two bodies were at or over the 8 KB cap (`pixelfx`, `flow-blocks`), so their old text is in a new `references/when.md` beside each. `flow-blocks` was already over the cap, and the short pointer adds a little.
- Under `.claude/` the bodies are untouched, so the old wording there survives only in git history. The exception is three installed copies of GHM's own skills, which I re-installed with `skillsGHM.py install`.

## PRs

None.

## Why nothing is committed

- `.claude/settings.json` lists `git commit*` and `git push*` under "ask". This run denies anything that would ask.
- My first try chained `git add -A` with a commit and was refused. I then staged by name, and the plain `git commit` was refused too. I stopped there and did not try another form.
- The same rules would block the push, so I did not try it or `gh pr create`. No agent run with these settings can do either.

## What happens to the work

- `agentsGHM.py launch` (`keep_work`, once `.github/workflows/agents.yml`) commits leftover changes, pushes the branch after verifyGHM and opens a draft PR with this report.
- It commits through the same gate. If the failing selftest repeats there, the commit is refused, and the changes are only in the run's artifact `agent-skill-tuner`, file `skill-tuner-uncommitted.diff`, kept 30 days.
- That diff leaves out the two new `references/when.md` files. Their text is the removed `description:` line of `pixelfx` and `flow-blocks` in the same diff.
- I have not seen that step run.

## Tell Max (from session start)

- graphify is not installed, so the code graph is off: `uv tool install graphifyy[mcp]`.
- rtk is not installed, so command output is not shortened: `ghm ready --install-tools`.

## Extra

None. The targets do not all hold.

## Decisions

1. **Get the work into a PR.** After the run, look for a draft PR from `agents/skill-tuner-20261231`. If there is none, download the `agent-skill-tuner` artifact and apply the diff. You type "apply the skill-tuner diff" to a session. NOW. Default: yes.
2. **Stop the selftest depending on the machine.** A session changes `moments.base` to build without transcripts. You type "fix the moments selftest". NOW. Default: yes, since it can block any agent's commit.
3. **Let agents commit and push their own branch.** As set up, they cannot. This needs your change to the launcher or the permission rules. You type "plan agent commits". LATER, at the next agents change. Default: plan it.
4. **Install graphify and rtk where agents run.** You type "add graphify and rtk to the agents workflow". LATER. Default: yes.

Reply line for the NOW items: `apply the skill-tuner diff if there is no PR, and fix the moments selftest`
