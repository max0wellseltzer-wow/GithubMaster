# loom, 2026-12-31

The work is finished and passes every proof, but it is **not committed, pushed or in a pull request**. This session was
refused `git commit`. The changes are in the worktree `.claude/worktrees/agent-loom` (decision 1).

## Targets

| Target | Before | Now | Command |
|---|---|---|---|
| glue.unrouted <= 4 | 5 | 1 | `python -B workshop/agents/agentsGHM.py check loom` |
| verify.failed == 0 | 1 (`gate`) | 0 | the same command; `python -B workshop/bench/verifyGHM.py` prints `VERIFY OK (8 proofs)` |

The brief said verify.failed was 0 at the start. The first `check loom` of this session said 1: the gate failed on
`moments.base` (`SELFTESTS FAILED (1 of 863)`). That fault was already on master.

## What changed

- **Findings to the factory (2 links).** `ghm factory owed` prints GithubMaster's open findings as ready `ghm factory add`
  commands. Today it finds 199, all from UNDONE.md's "A session could do it" list. It files tickets only with `--yes`, and
  never one whose title is already open. In any other repo it says there is no such list.
- **Dead references to verify (1 link).** `verifyGHM.py` now lists them as a note that cannot fail it. Today there are 4.
  It had no selftest, so it has one now.
- **All findings to `ghm` (1 link).** `ghm run signals` prints every open finding and who should act on it. `ghm agents`
  already means the AGENTS.md block, so I used the existing `ghm run` list. It cannot start an agent.
- **The gate fault.** The `moments.base` build read the real `~/.claude/projects`. The gate therefore failed on any
  machine where sessions had run. The rebuild it advised would have committed pieces of those sessions' commands: I ran it
  once, saw 44 commands counted into the file, and undid it. The build now uses an empty home.

For each link I cut the link in memory and ran that tool's selftest: it failed every time, and passes with the link in.
CONTRACT.md's two rows and three surface cases (30-contract, 41-run, 58-factory) changed on purpose.

## Pull requests

None. See decision 1.

## Left

- **LIVE.md into ladderGHM.** ladderGHM is a meter, so I did not touch it. Proposed change: in `evidence()`, let a FIRED
  row in `workshop/bench/LIVE.md` also count for the "rowed" rung (P3, "it ran in a paid session"). My read-only count
  (`python -B scratch/live_count.py`) says 100 pieces now at P2 have such a row, so P3 and above would go from 15 to 115.
  That would meet the `wake` agent's target of 75 with no new work. Decision 2.
- **The 4 dead references.** They belong to door-keeper: CLAUDE.md:4, CONTRACT.md:130, and the two mutation-plants skills.
- **The `start` proof passed, but its last line says `rtk.base needs rtk installed first`.** I did not check which presets
  that leaves unmeasured on this machine. To see: `ghm ready --install-tools`, then verify again.
- rtk and graphify are not installed here, so their pieces do nothing in these sessions. The same command installs them.

## Extra

None. The one finding still addressed to loom is the LIVE.md link.

## Decisions for Max

1. **Commit and open the draft pull request. NOW. Default: yes.**
   `.claude/settings.json` asks you before each `git commit` and `git push`, and nobody can answer in an unattended
   session, so it was refused. In the worktree, type:
   ```
   git add -u
   git commit -F scratch/loom-commit.txt
   git push -u origin agents/loom-20261231
   gh pr create --draft --title "GHM's findings reach the tools that act on them" --body-file scratch/loom-pr.md
   ```
2. **Should a LIVE.md run count as "ran in a paid session" on the ladder? LATER. Default: not until `wake` has finished**,
   because it would hand `wake` its target. To say yes: `loom 2 yes`.
3. **Let the unattended agents commit and push to their own branches? NOW. Default: yes.** The same rule should stop the
   other agents that need to commit. The fix is yours, since agents cannot edit that file: move `Bash(git commit*)`
   and `Bash(git push*)` out of `ask` in `.claude/settings.json`. The bans on force pushes and `--no-verify` stay. The cost:
   your own sessions here would no longer ask you either.
4. **File the factory's findings as tickets? LATER. Default: no, until undone-sweeper has cleaned the list.** The first item
   is a tournament you paused on 2026-12-14. To look: `ghm factory owed --top 5`. To file them: add `--yes`.

Reply line for the NOW items: `loom: 1 yes, 3 yes`
