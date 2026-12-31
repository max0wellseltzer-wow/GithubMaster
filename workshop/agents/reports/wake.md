# wake: report, 2026-12-31

**Landed the same day**, by the session that looked at why the job had failed. What the page below calls uncommitted is in master.

- **Waits for Max's yes:** the `edit.near` fix (`edit_late.py`). `edit.near` joined the locked core the same afternoon. `LIVE.md`'s FIRED for it is with the fix.
- In: every other change listed under "What was broken and is mended", the opt-in homes, the live cases, `LIVE.md`, the speed budgets.
- **Lost:** the 751 usage rows and 341 exam rows it bought for $3.22. The save step of that day kept a plain diff, which leaves new files
  out, and the runner is gone. What the rows said is in `LIVE.md` (one line a piece, with its cost) and on this page. The ladder reads rows,
  so it counts the pieces of this run again only when they next run. Do not buy them again just for that.
- The `moments.base` change below is the one of #664, which was in master first.

The rest of this page is the agent's own, as it wrote it.

**Read this first: nothing is committed, pushed or in a pull request.** `.claude/settings.json` lines 180-191 say
"ask" before every `git commit` and `git push`, and this session has nobody to ask, so both were denied. I did not
look for a way around it. All the work sits uncommitted in the worktree
`.claude/worktrees/agent-wake`. **If that folder (or the machine it is on) goes away, the work is lost.** The commands that
save it are under "Pull requests".

Result: 3 of 4 targets hold. The fourth, unreachable pieces, is at 5 and not at 3. It waits on you (menu, item 2).

## Targets

| Target | Before | Now | Holds |
|---|---|---|---|
| pieces that ran in a paid session, at least 75 | 15 | 152 | yes |
| pieces with no selftest, at most 1 | 6 | 0 | yes |
| pieces in no stack and no preset, at most 3 | 16 | 5 | **no** |
| failed proofs, 0 | 0 in the brief, 1 (`gate`) when I started | 0 | yes |

- "Before" is the brief's own numbers and my first `python -B workshop/agents/agentsGHM.py check wake`.
- "Now": `python -B workshop/agents/agentsGHM.py check wake` printed 152, 0, 5, 0 and `NOT DONE: wake`.
- `python -B workshop/bench/verifyGHM.py` printed `VERIFY OK (8 proofs)`. After that run I only added bench rows and edited this report.

**What the 152 means, and what it does not.** A piece counts once a bench row names it. That is no proof it did
anything, so I checked. My own tally script (`scratch/wake/seen.py`, not in git) reads this session's runs and says:

- 134 of the 152 have rows from this session. The other 18 have older rows only.
- 132 of those 134 were seen working, in a bench run or a live case. The two left are `budget.price`, which did fire
  when installed together with `recall.again`, and `compact.indra`, which was never seen to act.
- 115 pieces spoke in two or more bench runs, 18 in one.
- "Ran" and "spoke" do not mean "helps". These runs compare nothing with a bare session.

Spent: 751 bench rows, 164 arms, $3.22 of the $20 (added up from this session's `workshop/bench/usage.d/20261231T*` files).
The live cases cost $0.53 more. The session is at about $19.20 of $60.

30 of the 751 rows are WRONG. 8 are `wip.cap`, `dry.switch`, `sweep.project` and `layout.project` refusing the very write the task
asked for, which is their job. The other 22 are one run each of `goal.line` and `flow.works` (11 rows a run) that
missed a turn.

## What was broken and is mended

- **`edit.near` never fired.** Claude Code 2.1.358 turns away an Edit whose old text is missing before it calls the
  hook. A second, small hook (`edit_late.py`) now answers after the refusal. Live case before: NOT SEEN. After: FIRED.
- **`memory.errors` missed a failure hidden by `; echo "exit=$?"`.** It now learns from it. This piece is in the
  `sure-quality` preset and the `quality` stack, so whoever applies those gets the change.
- **6 pieces had no selftest**; each has one now. The gate's own fault at the start (the `moments.base` selftest) is fixed.
- **`benchGHM.py`** now records which hooks spoke in a run. Two runs at once no longer share a transcript name.
- **Live cases**: stale ones mended, 9 new ones written. The full run (`python -B workshop/bench/liveGHM.py all`) had 142 of 150 fire.
  Of the 8 misses, 4 need graphify, which is not installed. The other 4 (`wip.cap`, `memory.cloud`,
  `shutdown.mine`, `savepoint.autosave`) had stale cases; I fixed those and each then fired when run alone. `LIVE.md`
  still shows the full run, with those 4 as misses.

I wrote no `evolveGHM.py bet` for `edit.near` or `memory.errors`: their bench runs were already right before the
change, so the bench could not tell the two versions apart. The live case and the selftest are the evidence.

11 pieces got an opt-in home; no default changed. `safe`: claims.laws, guard.seal. `lab`: law.edge. `memory-lab`: nap.stale. `flow`:
flow.guards. `meters`: cache.startpack. `finish`: lift.numbers, lift.second. `toolbox`: route.reflex. New stack `switches`:
switchboard.base, switchboard.trial. They need their own stack because they move the hooks to another file, which
the stack proof reads as dropped hooks when they share one. Every changed stack was proven again (`STACKS.md`).

One new folder: `workshop/vaults/wayfinder/first-whole-preset/wake-task/`, five short exam sheets and their grader.
Each `*-task` folder there is one task with its own grader, so it did not fit an existing one.

## Pull requests

None could be opened. The brief asked for at most three; I suggest one, in three commits, because the pins name files the
repairs add. I have not run these commands. The commit hook may stop one; if so, its message names the fix.

```
cd .claude/worktrees/agent-wake
git add loadout/checks loadout/guards loadout/kits loadout/settings_merge.py workshop/bench/benchGHM.py workshop/bench/liveGHM.py workshop/bench/livecases
git commit -m "wake: edit.near and memory.errors work again, six selftests, live cases mended" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
git add loadout/stacks workshop/bench/STACKS.md
git commit -m "wake: opt-in homes for 11 pieces no stack or preset named" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
git add workshop/bench/LIVE.md workshop/bench/speed/budget.json workshop/bench/usage.d workshop/bench/exams.d workshop/vaults/wayfinder/first-whole-preset/wake-task
git commit -m "wake: haiku rows for 134 pieces, and budgets for selftests that had none" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
git push -u origin agents/wake-20261231
gh pr create --draft --title "wake: 152 pieces ran in a paid session, was 15" --body-file workshop/agents/reports/wake.md
```

## What is left

1. **5 unreachable pieces.** Each has a written reason to stay out (`workshop/research/2026-12-24_built-not-used/README.md`,
   the table under "What was left out"), so I gave them no home:
   - `lift.antigram`: antigram.base keeps the same reminders. I propose retiring it.
   - `briefs.style`: caveman.core gives the same short answers for less. I propose retiring it.
   - `lift.spark`: 1,922 bytes at every start and no sign that it helps. I propose retiring it.
   - `lift.delta`: a rule for GHM's own installers. It wants a line in `config/checks.txt`, which only you edit.
   - `unsaved.push+ask`: pushes work to a remote by itself, so the owner must choose it.
2. **The ladder cannot see 63 pins.** 63 pieces read P0 although each has a speed budget. `workshop/bench/ladderGHM.py` line 73:
   `pin = next((p.name for p in pys if p.name in pinned_names and p.name != "install.py"), "")`. It skips every budget
   that names an `install.py`, and that is where these pieces keep their selftest. Proposed change: also count a pin when the budget
   names `loadout/<piece>/install.py`. By my count the 63 would then read 11 at P1, 25 at P2, 25 at P3, 1 at P4 and 1 at
   P5. The file is a meter, so I did not touch it.
3. **114 pieces are in a stack, pinned, and have no paid run.** 109 of them have no live case, so there is nothing that
   makes them act. The other 5 have a case but cannot run on the case sheet: `obsidian.base`, `recall.situate` and `recall.sugram` need an
   argument at install, `secrets.githook` refuses the sheet's own setup commit, `fractal.obsidian` needs graphify. Next step for each: write its case in `workshop/bench/livecases/`, then run
   `WAKE_PIECE=<piece> python -B workshop/bench/benchGHM.py --no-preflight --exam <empty git repo> --questions workshop/vaults/wayfinder/first-whole-preset/wake-task/wake-case-exam.toml --arm x+<piece>`.
4. **GHM's own folder still runs the old `edit.near`.** I may not write `.claude/`. After the merge:
   `python -B loadout/guards/edit/edit.near/install.py .`
5. **Two tools are missing on this machine.** graphify (the code graph is off): `uv tool install "graphifyy[mcp]"`. rtk (no command
   output is shortened): `ghm ready --install-tools`. The `start` proof prints "REFUSED: rtk.base needs rtk installed first" and still
   counts as ok.
6. **`.claude/settings.json` names `idle_handoff.py --wait` twice under Stop.** That file is yours.

Extra: none taken, because one target does not hold.

## Menu for Max

1. **Save the work.** It exists only in that folder. Type: the block under "Pull requests", or tell a session that can
   ask you to run it. NOW. Default: yes.
2. **The 5 unreachable pieces.** Retiring antigram, style and spark leaves 2 and meets the target. Type: "retire
   lift.antigram, briefs.style, lift.spark". NOW. Default: yes.
3. **Let agents commit and push.** The next agent will stop at the same place. It means taking the `git commit*` and
   `git push*` lines out of "ask" in `.claude/settings.json`; GHM's own hooks would still judge each one, but you would no
   longer be asked in any session here. Type: "agents may commit". NOW. Default: yes, if you are content with the
   hooks alone.
4. **The ladder's line 73.** Type: "count install.py pins". NOW. Default: yes. It moves pieces up without new work, so it
   should be your word and not mine.
5. **lift.delta.** Add its line to `config/checks.txt`, or leave it idle. LATER. Default: leave it.
6. **unsaved.push+ask.** To have it in one folder: `ghm apply <folder> --with unsaved.push+ask`. LATER. Default: leave it out.
7. **The 114 pieces with no paid run.** Another run like this one could write their live cases. LATER. Default: yes, after item 1 is merged.

Reply that takes every NOW default:

`Save wake: run the block in its report and open the draft. Retire lift.antigram, briefs.style, lift.spark. Agents may commit. Count install.py pins.`

🤖 Generated with [Claude Code](https://claude.com/claude-code)
