# loom, 2026-12-30

**The work is built and proved, but it is not committed, not pushed, and has no pull request.** This session was refused
`git commit`. If the launcher's receipt says DONE, that is about the numbers only: the change exists in the worktree and
in this run's log, nowhere else. Decisions 1 and 2 below fix that.

## Targets

| Target | Before | Now | Command |
|---|---|---|---|
| glue.unrouted <= 4 | 5 | **1** (26 of 27 read) | `python -B workshop/agents/agentsGHM.py board --only glue.unrouted` |
| verify.failed == 0 | 0 at launch, **2** when I ran it before any edit | **0**, `VERIFY OK (8 proofs)` | `python -B workshop/bench/verifyGHM.py` |

The two failures before my edits:
- `gate`, on `moments.base`: a real fault, fixed (below).
- `speed`, on `assay_flip.py`: machine load. Its selftest passed alone in 2.6 s, and the later verify was `SPEED OK`.

What VERIFY OK does not cover here: rtk and graphify are not on this runner, so the `start` proof could not measure the
presets that need them (19 lines say "could not be applied here", from `benchGHM.py --startgate --budgeted`). It was
the same before my change.

## Pull requests

None. `.claude/settings.json` lists `git commit` and `git push` under "ask", and the launcher runs agents in "dontAsk"
mode, where an ask becomes a no. I tried the commit once and did not look for a way around it. Every agent launched this
way should meet the same wall.

## What I built

| Finding | Tool that shows it now | What you see |
|---|---|---|
| Commands and paths the docs name that are gone | `verifyGHM.py` | a `note` line for each, 4 today. It never changes the verdict or the exit code |
| Work for the factory: the agents' list, and the UNDONE.md items a session could do | `ghm factory offer` | `ghm factory add` lines to paste, 5 of 199 unless `--top N`. Nothing is filed without `--yes` |
| Every open finding and who acts on it | `ghm run signals` | the same list as `agentsGHM.py signals`. It cannot reach `launch`, which spends money |

- `ghm agents` was already taken (it prints the block for AGENTS.md), so I used the existing `ghm run` list instead of a
  new command. CONTRACT.md and surface cases 30-contract, 41-run and 58-factory changed with it.
- `verifyGHM.py` had no selftest. It has one now, and the gate runs it (one name out of the `GATED` list in
  `benchGHM.py`).
- **`moments.base` fix.** Its selftest failed on any PC that has Claude transcripts, because its table took in counts from
  `~/.claude/projects`. Running its `build` there would have written pieces of your commands into the repo. It now builds
  under a made-up home folder. Any agent's own session makes transcripts, so other agents' verify can fail on this too
  until the fix lands.

Proof the links are real: I took each one out in a throwaway worktree, and the moments fix too. That tool's selftest
failed all 6 times, and passed both times with nothing taken out. `offer --yes` was only run on a folder of tickets,
never on GitHub. No bet was written: the bench has nothing that measures these.

## What is left

1. **Saving the work.** Decisions 1 and 2.
2. **LIVE.md into `ladderGHM.py`.** It is a meter, so I only propose. In `evidence()`, a piece would also hold rung P3
   when LIVE.md has it as FIRED at a cost above 0. I measured the effect without changing the meter: pieces at P3 or
   above go from **15 to 107**. That would pass wake's target of 75 with no new work done, and LIVE.md only shows that a
   piece fired in one small-model run on 2026-12-11. I advise against it as written. Decision 3.
3. **The 4 dead references** verify now shows are door-keeper's: `CLAUDE.md:4`, `CONTRACT.md:127`, and the two
   mutation-plants SKILL.md files.

Extra: none taken. The only item left for loom in `signals` is LIVE.md.

## Decisions for Max

| # | What it means | What you type | When | Default |
|---|---|---|---|---|
| 1 | Agents cannot save work. A normal session changes `session()` in `agentsGHM.py` so its own `policy()` answers these asks. You are still asked in your own sessions. The change is not written or tested | `1 yes` | NOW | yes |
| 2 | Save this change. A normal session applies the patch, runs verify and opens a draft PR. The patch is `scratch/loom.patch` in this worktree. On a GitHub runner the worktree is gone: take the `agent-loom` artifact (kept 30 days), whose log holds the whole patch | `2 yes` | NOW, before the artifact expires | yes |
| 3 | Should a LIVE.md run count as rung P3? | `3 no`, or `3 own rung` to show it beside P3 without counting it | LATER | no |

Hold the other agents until 1 is done, or they will also end with unsaved work.

Reply line: `1 yes, 2 yes`
