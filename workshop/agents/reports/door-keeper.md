# door-keeper, 2026-12-31

All four targets hold. **I did not commit, push or open the pull request:** `git commit` is under `ask` in this repo's
settings, and a headless run has nobody to say yes. The changes are uncommitted in the worktree for the agents
workflow to commit through the gate, push and open as a draft.

## Targets

`python -B workshop/agents/agentsGHM.py check door-keeper` printed `DONE: door-keeper`.

| Target | Before | Now |
|---|---|---|
| surface.unpinned <= 5 | 28 | 5 |
| docs.dead_refs <= 2 | 4 | 1 |
| finder.held_miss <= 38 | 37 | 37 |
| verify.failed == 0 | 1 | 0 |

- `python -B workshop/bench/surfaceGHM.py`: `SURFACE HOLDS: 121 ghm commands print what they promised` (was 89).
- `python -B workshop/bench/verifyGHM.py`: `VERIFY OK (8 proofs)`. Before my changes it printed `VERIFY FAILED: gate`.
  The brief named `surface` as the failed proof; it passed when I ran it before changing anything.

**Read the 28 to 5 with this in mind:** of the 23 rows newly pinned, 10 pin something the command does, and 13 pin only
a refusal, a usage text or `--help` (the real run needs the network, money, a server or data that changes). Each of
those 13 says so in its case cell in CONTRACT.md. The 5 left are init, update, serve, setup and console.

## What changed

- **The gate failure.** Building the `moments` table read this PC's past Claude sessions, so it failed on any PC that
  had some, and `install.py build` would have written pieces of them into a tracked file. It now reads none, and its
  selftest proves it.
- **Four commands, found while pinning.** `ghm away --repo <missing>`, `ghm sync --compare <missing>` and
  `ghm prune --days abc` crashed; they now refuse in one line. `ghm prune` also counted a comment line as a workspace.
  `ghm shelf --help` and `ghm sync --help` ran instead of helping.
- **Surface test.** 32 new cases. A case can now give a command one line of input (` <<< `), used by `ghm mcp`.
- **CONTRACT.md.** 23 rows moved out of "Not tested here". The `cpu` row also had its columns shifted by one.
- **Two `mutation-plants` skills.** The user's file now reads as a placeholder: `<repo>/tests/plants.py`.
- **Finder** (`loadout/hearGHM.py`): six weights, and same-meaning words (five new groups, two extended), kept only where they helped the
  tune, fresh and real sets. The exam's own scoring code is unchanged.

Not checked: the new cases on Windows or in GitHub's test run. `verifyGHM.py` lists two timing lines for `moments`
hooks under `strain`; it passes, and I changed neither hook.

## Finder

| Questions answered right first (and shown at all) | Before | Now | With the words in decision 2 |
|---|---|---|---|
| tune, 110 | 93 (106) | 100 (108) | 103 (109) |
| fresh, 30 | 24 (27) | 25 (28) | 25 (28) |
| real, 56 | 42 (44) | 45 (49) | 48 (50) |
| held, 70 | 33 (44) | 33 (44) | 33 (44) |
| 30 new ones, below | 11 (15) | 11 (17) | 11 (18) |

**The finder did not get better at first answers on questions it had never seen.** It improved where it was fitted.

A helper that never saw the finder or its exam wrote the 30. I saw which of them missed when I first graded them, but
the changes came from a search that read only tune, fresh and real.

```
held | how much money did my sessions burn this week | ghm usage; budget.bill
held | something's off with the setup in this folder, just repair it | ghm fix
held | rip all this stuff back out of my project | ghm uninstall
held | what's it going to add to my repo before I agree? | ghm plan; ghm go; ghm apply
held | two of my folders make Claude act differently, why? | ghm compare
held | worked fine last week, which change messed up my setup? | ghm bisect; bisect.gallop
held | keep working while I sleep, but twenty bucks max | ghm away; ghm nightshift; factory.work
held | who else is busy on this laptop right now | ghm cpu; run.cpu
held | freeze everyone, nobody touches anything until I say | ghm cpu; dry.switch
held | which of my open PRs are dead and which need finishing | ghm fleet
held | got a "not allowed" message, what's actually stopping me? | ghm blocked
held | swap one word across all files without a long chat | ghm hands; route.hands; tools.codemode
held | try a sketchy command without it touching my real stuff | ghm quarantine
held | my other coding AI ignores all the rules set up here | ghm agents; mirror.agents
held | it keeps hammering the same broken command again and again | breaker.trip; loop.repeat
held | it told me it pushed but GitHub shows nothing | claims.deeds
held | never let it overwrite the history on the remote | guard.forcepush; deny.base
held | stop API keys from sneaking into my code | secrets.write; secrets.githook
held | after clearing it rereads all the same files, such a waste | recall.ledger; packet.state; packet.handbrief
held | pages of green test output keep clogging the chat | trim.quiet
held | it just edited the test so it would pass! | guard.shortcut; cut.ask
held | it keeps writing functions we already have | dupes.graph; dupes.clones; rebuild.island; rebuild.judge; graphify.base+map
held | warn me before this chat gets crazy expensive | budget.cap; budget.meter; budget.stop; meter.glance
held | I did a hard reset and my work is gone, help | rescue.reflog; savepoint.prompt; savepoint.autosave
held | why is the build on GitHub red again | watch.ci; rerun.ci
held | where did we run into that error in an old chat? | index.sessions; memory.errors
held | the helper agents send back huge essays | subagents.card; route.allowance; caveman.sub
held | when I mention deploys, remind me to bump the version | capsule.cue
held | translate my app's buttons and menus into Spanish | none
held | set up a Postgres database for my app | none
```

## Left

- Commit, push, draft pull request: the agents workflow does it. If it does not, in the worktree:
  `git add -A && git commit && git push -u origin agents/door-keeper-20261231 && gh pr create --draft`.
- The 30 questions and the drafted words: only you edit `loadout/hear.txt` (decisions 2 and 3).
- CLAUDE.md:4 names `workshop/archived/`, which is not there (decision 4).

## Pull requests

None opened by me, for the reason at the top.

## For Max

The hooks asked me to tell you: graphify and rtk are not installed on this runner, so the code graph and output
shortening are off (`ghm ready --install-tools`).

1. **Merge the draft pull request** the workflow opens from `agents/door-keeper-20261231`. Type: `merge it`. **NOW.**
   Default: merge once its checks are green.
2. **Add these words to the exam's `say` lines** (append to a line that exists, else add one). Type: `add the words`.
   **NOW.** Default: yes.
   - `ghm uninstall`: how do I remove it from my project, take it all out
   - `guide.whyline`: why does this line of code exist
   - `ghm bisect`: what broke since yesterday
   - `cut.ask`: ask me before deleting stuff
   - `ghm preset`: every session starts with a preset applied
   - `claims.numbers`: never report a value you cannot prove
   - `dupes.graph`: stop it rebuilding what already exists
   - `sweep.project`: out of disk, clear the temp and build files
   - `gate.base`: fix everything before you call yourself done
   - `rescue.reflog`: bring back a branch I deleted
3. **Add the 30 questions as `held`.** This raises the misses from 37 of 70 to 56 of 100, so the target of 38 in
   `workshop/agents/door-keeper/agent.json` has to move with it. Type: `add the 30, target 57`. **LATER.** Default:
   add them and set 57.
4. **CLAUDE.md line 4.** Type: `drop the archived sentence`, or nothing. **LATER.** Default: leave it.
5. **Agents cannot commit** (`git commit` asks). The workflow saves their work, but only if the gate passes there.
   Type: `leave it` or `let agents commit on agents/ branches`. **LATER.** Default: leave it.

Reply line for the NOW items: `merge it, add the words`

🤖 Generated with [Claude Code](https://claude.com/claude-code)
