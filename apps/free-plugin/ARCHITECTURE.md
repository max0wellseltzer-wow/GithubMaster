# GHM Jr architecture (v2): one door, many rooms

GHM Jr is not a small copy of GithubMaster. GHM is built for Claude Code: hooks, a repo, a bench, many sessions.
A free claude.ai account has none of that. It has a chat, Sonnet, a Python sandbox, Memory, 5 Projects, 1 custom
connector, and a usage limit that every message eats into. GHM Jr is laid out for that.

## What a free account pays for, and what it lacks

| Fact (free plan) | What it means for the layout |
|---|---|
| Every installed skill's description is sent with every message | Install few skills. Measured standing cost: 73 skills = +2,633 tokens per message; 7 skills = +338 |
| Claude seldom picks a skill by itself when many are installed (1/80) | One front door, switched on by "ghm", a memory line or project instructions |
| Files inside a skill folder cost nothing until read | Put the playbooks there, as rooms opened on demand |
| Sonnet already answers easy one-shot questions well | Spend effort where it fails: arithmetic, counting, long pastes, claims, long chats |
| No hooks, no Claude Code | Rules live in text; checks run as sandbox scripts |
| Python sandbox, PyPI reachable | Do numbers and checks in code, never in prose; graphify for big uploads |
| Memory on, no chat search | One memory line switches ghm on; exact state lives in a file |
| 5 Projects; project files cached, count less | One Project per long goal, with a STATE.md that carries across chats (workspace room) |

## The parts

1. **Door: `ghm` skill.** The only description written to trigger. Holds the reply rules (answer first, exact
   words, compute in code, claim only what was checked, usage meter) and the routing table.
2. **Direct skills (6):** code-map, debug-root-cause, code-review, explain, handoff-packet, claim-check. Kept as
   real skills because they are the most used and can be called by name without the door.
3. **Rooms (67):** `skills/ghm/rooms/<name>/ROOM.md` plus their scripts. Opened by the door's table, by
   `routes.md` when the table is unclear, or by the user ("ghm room steps").
4. **Tools:** stdlib or PyPI scripts inside the rooms (code-map's graphify map, scrub, seal, notes lint, page
   check, quote check, image cost...). They run in the chat's own sandbox.
5. **Workspace:** a free Project with ghm switched on in its instructions and a STATE.md file (goal, next steps,
   settled decisions, dated facts, open asks), rewritten on "save state" and re-uploaded by the user.

## Switches, from least to most effort

- per message: start with `ghm`
- every chat: memory line `Remember: at the start of every chat, load the ghm skill from ghm-free`
  (measured: 5-33% more per everyday chat in 3 of 4 chats, no quality gain; per task is the default)
- per goal: workspace room puts the same line in a Project's instructions

## How it is checked

- `pack.py --selftest`: every room is in the door's table and in routes.md; every script a room names exists;
  descriptions stay under 330 characters; the zip build is repeatable.
- Routing bench: one realistic request per skill or room; counts how often the right playbook opens.
- Hard quality bench: 20 tasks with exact answers checked by code (sums, loans, dates, counting, a needle in a
  2,500-line log, subtle bugs, false premises, strict formats), bare Sonnet vs ghm.
