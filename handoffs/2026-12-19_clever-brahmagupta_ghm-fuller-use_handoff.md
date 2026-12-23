---
date: 2026-12-19
branch: claude/clever-brahmagupta-0xvgkj
---
# Handoff: GHM fuller use: the meter counted wrong, the surface had 3 breaks, the shelf is listed

## The prompt, elevated (Max's ask, rewritten so a session can finish it)

> Max: "bring the amount of GHM we use from 30% to something like 50%; see what we can build with its parts.
> Just as an option, used rarely, not a waste: all the useful tools we have built and tested should be reachable."

Goal: every GHM piece that is built AND benched is either in use or one command away, and the % that says so
is honest. Use, not relabelling: a number moves only because something ran.
Done when:
1. `python -B workshop/bench/fulluseGHM.py` counts what really ran (no part stuck at 0 by its own blind spot).
2. One real build walks the `ghm` surface end to end (new, fit, plan, apply, doctor, clinic, compile, law,
   almanac, fortune, api, prune, uninstall) in `ghm play` sandboxes; every break found is fixed or listed here.
3. `python -B workshop/bench/fulluseGHM.py --shelf` lists the benched pieces no stack names, each with the
   one command that adds it, and one of those commands is proven.
4. `python -B workshop/bench/verifyGHM.py` prints VERIFY OK.
Don't: put shelf pieces into stacks (that is always-on, Max asked for on-demand); bench new pieces here.
Then: draft PR. Stuck: name the blocker, stop.

## What was done

- fulluseGHM: skills read 0/49 because this repo denies the Skill tool (tool cut) and a skill is reached by
  Reading its SKILL.md, which was not counted; SubagentStart looked for the `Task` tool, now named `Agent`.
  Both fixed, selftest covers both. Before: 45.9% (stacked 75.5, benched 50.8, hooks 57.3, skills 0).
- Surface walk on a throwaway prototype ("habits CSV -> weekly streak report"): 22 of 27 steps as documented.
  Fixed: `ghm law fit` (hashed usage.txt, now usage.d/: read through rowsGHM), `ghm api ... | head`
  (BrokenPipe traceback), `ghm apply <new prototype> frugal` (stopped at 3 of 12: graphify's git hooks need
  git; now skipped until git init, graph_fresh.py adds them). Proven: STACK OK frugal; doctor 10 faults -> 1
  (no git yet, honest).
- `fulluseGHM.py --shelf`: 21 pieces (18 kits, 3 starts) built and benched, in no stack. `ghm apply <ws>
  frugal --with tests.near` proven in a play sandbox: STACK OK, NOTHING LEAKED.

## Open, in order

1. `ghm uninstall --yes` leaves a hook naming `.claude/hooks/graph_fresh.py` behind (doctor after: 3 faults).
2. `ghm play new prototype {ws}` refuses: the play sandbox's ws is not empty. `new` needs a fresh path in play.
3. `ghm spell '? streak'` refuses; the help line advertises `?` as find. Contract or spell is wrong.
4. benched is 50.8% (217 pieces "not benched yet"): the only way up is the full bench, which costs tokens.
5. A `ghm shelf` door (ghmGHM `passing`) would put the shelf on the surface; it needs a CONTRACT row and a
   surface case, so it was left for a session that changes the contract.
