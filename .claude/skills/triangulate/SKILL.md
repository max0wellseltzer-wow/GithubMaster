---
name: triangulate
description: From one existing thing, finds what to build next (opposite, adjacent, parallel, triangulated). Use when asked "what should we build next", to "triangulate" from a feature, or for ideas next to one thing.
disable-model-invocation: true
---

Turns one thing that already works (a piece, a hook, a skill, a file) into ideas that fit beside it.
The 2026-11-28 session used it on 7 GithubMaster favourites; that run is the example below.

## The five relations

| Relation | Question | Example (from 2026-11-28) |
|---|---|---|
| opposite | what does it refuse, hide or do before? build the one that allows, shows or does after | guards refuse before; `rescue.reflog` says the way back after |
| adjacent | what does it hand off to, or take from? build the neighbour | `hookkit.run` now logs what it swallows; `watch.swallowed` reads that log |
| perpendicular | same mechanism, aimed at a different subject | `watch.mood` reads the owner; `watch.selfmood` reads the session |
| parallel | same subject, one size up or down | `git log --follow -p` for a file; `guide.whyline` for lines; `claims.tests`, `claims.files` |
| triangulated | two existing things that, joined, make a third neither makes alone | evolveGHM's bet + any repo: `bet-first` skill |

## Steps

1. Name the thing and say in one line what it does. Read its file; do not guess.
2. For each relation, one candidate, one line: what it does, what kind (guard, check, kit, skill, stack).
3. Before building any, search for it: `graphify query "<words>"` or `grep -r`. Already there: extend it, drop the idea.
4. Keep only candidates that can be tested in a selftest without a network. Build those the house way:
   `loadout/<kind>/<thing>/<thing>.<variant>/` with `install.py` and a script on `kits/hookkit.py`.
5. Show Max a table: thing, relation, piece built, selftest result. Ask before saving any rule or memory doc.
