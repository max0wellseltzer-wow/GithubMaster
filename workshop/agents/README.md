# Bounded agents for GithubMaster

Ten agents, each with one goal, targets judged by code, and hard stops. They make GHM's own meters move by about 5x.
The architect's branch is claude/agent-architect. It also did the cheap, checkable parts of the work up front, so
no agent has to re-read what was already found (see "Done on this branch").

Each agent is a folder here: agent.json (model, tools, caps, targets, push rights), system.md (its role) and
first.md (its first message, with the briefing). RULES.md is put in front of every system prompt.
`agentsGHM.py` measures, launches and judges them. BASELINE.md has the numbers. INVENTORY.md lists every function and
which agent or meter covers it.

## Launch order

| Rank | Agent | Model | Caps (turns, model $, minutes, bench $) | Moves | Expected gain |
|---|---|---|---|---|---|
| 1 | pr-lander | opus | 300, 50, 300, none | prs.undecided 29 to 5 or fewer, prs.conflicting 4 to 0 | 29 open PRs (about 45k lines) become cards Max decides in one reply; every later agent starts conflict-free |
| 2 | wake | opus | 400, 60, 360, 20 | ladder.p3plus 15 to 75 or more, ladder.no_selftest 6 to 1, pieces.unreachable 16 to 3, verify.failed to 0 | 5x the pieces proven in a real session; the "get more of GHM working" agent |
| 3 | loom | opus | 300, 40, 300, none | glue.unrouted 11 to 4 or fewer (20 at master), verify.failed to 0 | the glue agent: every meter's findings reach the tool that acts on them |
| 4 | sharpen | sonnet | 300, 30, 240, none | guards.unnoticed 63 to 12 or fewer | 5x fewer planted faults that a guard's own selftest misses |
| 5 | bench-buyer | sonnet | 200, 15, 480, 40 | bench.missing 11 to 2, vows.owed 6 to 1, bench.unstamped 13 to 2 | the default-preset question and the owed promises settled by bought runs, every verdict stamped |
| 6 | door-keeper | sonnet | 300, 30, 240, none | surface.unpinned 27 to 5, docs.dead_refs 4 to 2 (11 at master), finder.held_miss no worse than 38 | 5x more of the ghm surface pinned by snapshots; docs that only name what exists |
| 7 | skill-tuner | sonnet | 400, 30, 300, none | skills.over_cap 285 to 57, skills.no_trigger 15 to 0, finder no worse | 5x fewer skill descriptions cut off in Claude Code's listing |
| 8 | undone-sweeper | sonnet | 300, 25, 240, none | undone.triage 94 to 19 (the 165 waiting on Max are his: no target) | the unsorted pile sorted 5x by evidence; one decision menu for Max |
| 9 | fleet-keeper | sonnet | 200, 20, 180, none | fleet.faults 21 to 4, fleet.maestro_behind 1 to 0 | sibling workspaces alive again; vendored skill-maestro level with upstream |
| 10 | clinic-rounds | sonnet | 200, 20, 240, none | clinic.findings to 20% of the count at launch | 5x fewer clinic findings; runs only on Max's PC, where the transcripts are |

Why this order. pr-lander goes first because the open PRs touch the same files every other agent edits. wake and
loom can then run side by side: wake edits pieces and the bench, loom edits consumers (factory, nextGHM, checkupGHM).
sharpen comes after wake because both touch selftests. door-keeper and skill-tuner both move the finder, so run them
one after the other, not together. undone-sweeper and fleet-keeper can run at any point. clinic-rounds needs Max's PC.

All ten at full caps cost at most $320 of model time plus $60 of bench runs. Each one stops at its first cap.
The bench cap covers every paid run an agent starts, wherever its rows go: its `claude` is paid.py, which gives each run its share of one
spend book (`~/.githubmaster/agents/books/`) and starts nothing when the book is empty.

## Run one

Needs Python 3.11+, git, a signed-in Claude Code (or ANTHROPIC_API_KEY), and claude-agent-sdk. With uv installed the
SDK is fetched for the run; otherwise `pip install claude-agent-sdk`. pr-lander, fleet-keeper and undone-sweeper also need gh.

```
python -B workshop/agents/agentsGHM.py board                     # every meter now (add --slow for verify and forged)
python -B workshop/agents/agentsGHM.py launch wake --dry-run     # prompts and caps; spends nothing, makes no worktree
python -B workshop/agents/agentsGHM.py launch wake               # one bounded session in its own worktree
python -B workshop/agents/agentsGHM.py check wake                # exit 0 when every target holds
python -B workshop/agents/agentsGHM.py next                      # the next agent in launch order, one per call
```

They run where you start them: Max's PC or a cloud session, one at a time (`next`, or `launch` for each in turn). The
GitHub Actions route (`.github/workflows/agents.yml`, started by hand on GitHub's runners) is gone: Actions starts no
job on this account (2026-12-31). Nothing starts an agent on a clock, as before. A commit from an agent's worktree
runs the gate, and its push needs `verifyGHM.py` to have passed on its files (.githooks/pre-push).

`next` launches the first agent in the order above that has no DONE receipt. An agent that stopped short waits
for `launch <agent> --resume`, so `next` never relaunches one on its own. Each agent finishes its whole briefing and,
only when its targets hold with caps to spare, takes up to 3 small extra items from `signals` (RULES.md).

A launch works in .claude/worktrees/agent-NAME on the branch agents/NAME-YYYYMMDD and ends in a pull request plus a
receipt (workshop/agents/receipts/NAME.json, before and after, cost, stop reason) and a report
(workshop/agents/reports/NAME.md, ending in a decision menu of at most 7 items). Until this branch is merged,
agent branches are cut from this checkout's HEAD, so their PRs stack on it. Merge this PR first.

## Run one in plain Claude Code (no SDK, no API key, no helper)

Every agent can be done by hand in an ordinary Claude Code session (CONSTITUTION article 25). Three steps:

```
python -B workshop/agents/agentsGHM.py brief wake                # makes its worktree, writes its whole task into it
cd .claude/worktrees/agent-wake                                  # (brief prints the exact path)
claude "Read .claude/agent-brief.md and do the task it gives you, to the end."
```

When that session has ended, back in this folder: `python -B workshop/agents/agentsGHM.py check wake --record`.
The same code judges it and writes the same receipt a launch would (DONE, STOPPED, or VOID if a judge was touched),
so `next` moves on. The one difference: nothing stops a plain session at its caps; the brief tells it to keep them.

## Nothing is done twice

- A launch puts "Earlier work" under the agent's first message: its own last report, the other agents' reports, and every
  `agents/` branch whose work is not in master, with the command that takes it up (`earlier` in agentsGHM.py).
- A launch saves what the agent made whatever way it ended (`keep_work` in agentsGHM.py, the save step of the retired
  agents workflow): work it left uncommitted is committed through the gate; work the gate refuses goes to its branch as
  `reports/NAME-refused.diff`, with the report beside it, and into git stash; a copy of the diff stays in
  `$GHM_DATA/agents/`. The branch is pushed, with a draft pull request when `gh` is there, only after `verifyGHM.py`
  passed in the worktree; otherwise the launch says so and leaves it local.
- What a run found out goes into three places in the same pull request: its report, the agent's `first.md` ("What I already
  found") when that is out of date, and a round in `workshop/bench/PROOF.md`, which is read before anything is tested.

## When a launch stops

The line after `FAILED` or `STOPPED` says why, in the stop's own words, and the one step that fixes it: log in,
a key that needs its workspace ID, a used-up plan, no credits. A launch prints one line per tool the agent uses, so
a quiet window means a quiet agent. A worktree a failed launch left behind (a receipt and nothing else) is made fresh
from today's master by `--again`; one that lost its .git is set aside, never deleted.

## What this work holds true

CONSTITUTION.md articles 20 to 25 were born from building and running these agents, each held by code the checkup
verifies. SEED.svg draws them as a Seed of Life around article 16 (Max's own words outrank the tools' rules), made by
`agentsGHM.py seed` from the page; the selftest fails if the drawing and the page part.

## How each agent is bounded

- Goal: the targets in agent.json. Done: `agentsGHM.py` measures them after the session. The agent's own word
  does not count, and neither does a meter it changed: the meters are protected, and a branch that touches one ends
  VOID (JUDGES in agentsGHM.py).
- Stops: max_turns and max_budget_usd (enforced by the SDK), wall-clock minutes (asyncio), and bench dollars (one spend
  book for every paid run it starts, paid.py; the policy hook refuses the next bench command too).
- One run: a DONE receipt refuses a relaunch. CAPPED, STOPPED or FAILED needs --resume (same session) or
  --again "why".
- Never recurring. The policy hook denies crontab, schtasks, launchctl, nightshift setup/schedule/loop/run, chain on,
  everywhere on, ghm away and claude -p. It also denies a push to master or main, force pushes, --no-verify,
  merging or closing PRs, and repo settings. It protects CLAUDE.md, CONSTITUTION.md, config/checks.txt,
  config/twins-allowed.txt, .claude/settings.json, .githooks/, .mcp.json and this folder.
- `python -B workshop/agents/agentsGHM.py --selftest` proves the policy, the parsers, the targets and a stand-in
  launch without spending tokens.

## Synergy

```
pr-lander --cards--> weekly page          wake --usage rows--> ladder, nextGHM, crownGHM, fulluse
    | lands PRs: no conflicts for all       | repaired pieces --> sharpen's targets
loom --wires signals--> nightshift (step 4d), factory, weekly, nextGHM, checkupGHM
    | leftover findings of every agent become nightshift targets and factory tickets after the agents stop
sharpen --stronger selftests--> safer merges (pr-lander), repairs (wake), rewiring (loom)
bench-buyer --verdicts--> ASKED.md wishes, weekly page; its rows move pieces up wake's ladder
door-keeper --pinned surface--> pr-lander and loom can change internals safely; ghm_mcp serves the same surface
skill-tuner + door-keeper --> the finder (both held to no regression on the held-out set)
undone-sweeper --"a session could do it" items--> factory tickets (through loom); its menu --> weekly page
fleet-keeper --what breaks on real repos--> fixes for wake and door-keeper; skill-maestro v20.2 into every session
clinic-rounds --bets--> evolveGHM; fixes --> pr-lander; repeat errors --> incidents for the vaccine
```

`agentsGHM.py signals --json` is the shared bus: every meter's open findings as work items, each named with the
consumer that should act on it. Nightshift reads it now (task.md step 4d), and so does the weekly page (receipts and
the owner-only counts).

## Done on this branch (so the agents start further on)

- benchGHM: `<preset>+<piece>` arms, and `x+<piece>` for the piece alone. Before this, ladderGHM's P3 advice
  ("an arm x+<piece>") was an arm the bench refused. Includes install_piece (installs the pieces it needs first),
  arm_sha for the rows' pieces_sha, arm_selftest cases, and pieces with a + in their name.
  ladderGHM's rowed check now finds those pieces too.
- weeklyGHM: a new part reads the agents' receipts and the counts only Max can lower (UNDONE waits, ASKED partly/no,
  owed vows), through agentsGHM.measure, wrapped in part() like the others, with a selftest.
- nightshift task.md step 4d: one item from `agentsGHM.py signals --json`. glue.unrouted went from 20 to 11.
- Docs: 7 of the 11 dead references fixed (README.md x2, the deeper map in workshop/maps, pocket README, breed-to-build, two skills).
  CLAUDE.md and CONTRACT.md were left alone: CLAUDE.md is Max's, and CONTRACT.md is printed by the surface case
  30-contract, so the door-keeper changes it together with that snapshot.

## Verify this branch

```
python -B workshop/agents/agentsGHM.py --selftest
python -B workshop/bench/benchGHM.py --selftests --changed
python -B loadout/weeklyGHM.py --selftest
python -B workshop/bench/verifyGHM.py                            # VERIFY OK
python -B workshop/agents/agentsGHM.py board --only glue.unrouted,docs.dead_refs
```
