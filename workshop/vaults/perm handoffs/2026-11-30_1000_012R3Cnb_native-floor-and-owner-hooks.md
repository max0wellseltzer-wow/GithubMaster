# Handoff 2026-11-30 10:00, session 012R3Cnb: the C++ floor, owner-facing hooks, and the ideas behind them

Asked by Max: "write a handoff so the inspiration from this session is not lost". Merged: PR 109, PR 112. This
note keeps what was built, why, and the ideas not built yet.

## What exists now

| Thing | Where | What |
|---|---|---|
| C++ floor | `loadout/plugins/native/` | one program `ghm` holds C++ ports of plugin hooks; `run.sh` runs it when a build exists, else Python. guard 13/13, guide 9/13, find 6/7, lean 0 |
| parity | `native/parity.py`, `cases_<plugin>.py` | each port and its Python run on the same events in twin repos; answers and state must match. 653 events, PARITY OK, ~9 ms vs ~48 ms |
| owner.todo | `kits/remember/owner/owner.todo` | every "👉 YOU" line kept; shown at session start; "my todo" lists, "done 3" ticks |
| watch.merge | `kits/watch/watch/watch.merge` | "can I merge?" → 7-line checklist from git and GitHub; one nudge with steps and what the merge ships; "merged" checked with GitHub; "can I close?" checklist |
| watch.ci | `kits/watch/watch/watch.ci` | why CI failed, once per reason (billing named as billing) |
| tests.flaky | `kits/test/tests/tests.flaky` | a failed test command re-run once; flaky said so |
| sweep.hookfiles | `checks/sweep/sweep.hookfiles` | hook-written files in `.claude/` kept out of `git status` (local exclude) |
| docs.commands | `checks/docs/docs.commands` | `/plugin` lines and `python x/y.py` paths in a .md checked when it is written |
| public pages | `loadout/plugins/<plugin>/public/` | README per plugin with correct install lines; CI, CHANGELOG, .gitattributes written by `pluginGHM.py` |

All in orbit's third ring and in a plugin: ghm-guide carries owner.todo, watch.merge, watch.ci; ghm-lean
carries tests.flaky, sweep.hookfiles, docs.commands.

## The ideas that worked (the inspiration)

1. **Answer from code, not from the model.** "Do I merge yet?" was a question Max had to ask Claude, and Claude
   could guess. watch.merge answers from git and GitHub, line by line, with who fixes each ❌. Same pattern
   could answer: "is it pushed?", "what did this session change?", "is the build green here?".
2. **Ask what the owner is stuck on, then make a hook own it.** owner.todo exists because Max said "you got to
   tell me when I have to do something". Each frustration Max types is a hook waiting to be built.
3. **Triangulate one good thing** (`.claude/skills/triangulate/SKILL.md`): opposite, adjacent, perpendicular,
   parallel, triangulated. Applied to watch.merge it gave: after-merge check (opposite), owner.todo ticking
   (adjacent), "can I close?" (perpendicular), "what the merge ships" (triangulated with git log).
4. **Run it live before calling it done.** watch.merge passed its selftest and still had 3 bugs on the real
   repo: a branch pushed under another name, a worker started more than 2 MB back in the transcript, and the
   selftest quoting a real worker id. docs.commands on the real repo found 4 kinds of false alarm. Every new
   hook: run it on this repo once.
5. **Port for speed, prove by parity.** Python stays the rule; a port that cannot be proven equal is not
   shipped. Starting Python is ~40 ms of every hook.
6. **A billing stop is not a code failure.** Hooks that read CI must tell the two apart (annotations:
   "spending limit", "payments have failed").

## Ideas not built (in order of value)

1. ghm-lean's C++ port: the worker was stopped before writing anything. Same method as `find.cpp`.
2. read_outline, goal_line, shutdown_stub, usage_window, price_tag stay Python (reasons in `native/README.md`).
   goal_line and shutdown_stub pick `~` as the repo when installed as a plugin: a Python bug to fix.
3. watch.merge ⏳ lines could say how long: "CI usually takes 4 min", "worker running for 12 min".
4. docs.commands found real stale paths in old notes (`workshop/vaults/demo/VAULT.md`,
   `workshop/vaults/languages/longrun.md`, `loadout/rentGHM.py` in a research report). Fix or leave as history.
5. Public repos `ghm-lean`, `ghm-guard`, `ghm-find`, `ghm-guide`: Max creates them empty, then says "repos
   made"; export is ready (`pluginGHM.py`), MIT.
6. Windows: the `ghm` .exe builds (MinGW, 0 warnings) but was never run (Wine crashes in the container).

## Rules learned this session

- Mark owner actions with "👉 YOU:" (owner.todo depends on it).
- Do not tell Max again that GitHub jobs do not run (billing): he knows.
- A merged PR's branch with commits not in master: merge master in, never force-push.
