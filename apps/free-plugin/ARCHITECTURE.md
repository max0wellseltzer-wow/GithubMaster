# GHM Jr architecture (v3): a usage saver with a door and rooms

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

1. **Door: `ghm` skill (2.6 KB), on in every chat via one memory line.** Usage rules only: count the user's
   messages and add the handoff packet at 8, 16, 24; never reprint; never echo uploads; short by default. Quality
   rules were dropped: current Sonnet matched them in every test.
2. **Direct skill (1):** code-map. The handoff packet template lives in the door: at 8, 16, 24 messages the
   reply itself ends with a `ghm continue` block the user copies into a new chat (no extra turn).
3. **Rooms (75):** `skills/ghm/rooms/<name>/ROOM.md` plus their scripts. Opened by name (`ghm <name>`), by
   `routes.md` when the table is unclear, or by the user ("ghm room steps").
4. **Tools:** stdlib or PyPI scripts inside the rooms (code-map's graphify map, scrub, seal, notes lint, page
   check, quote check, image cost...). They run in the chat's own sandbox. Six are ported from main GHM
   with no hook kit: tiers (confidence tags), instr_lines (instructions diet), flip and same_tests (test strength),
   provenance (lasting notes), repeats (what you keep re-sending, from a claude.ai export).
5. **Workspace:** a free Project with ghm switched on in its instructions and a STATE.md file (goal, next steps,
   settled decisions, dated facts, open asks), rewritten on "save state" and re-uploaded by the user.

## Switches, from least to most effort

- per message: start with `ghm`
- every chat: memory line `Remember: at the start of every chat, load the ghm skill from ghm-free`
  (the default in v3: with the handoff offers it cost 58% less on a 24-turn project)
- per goal: workspace room puts the same line in a Project's instructions

## How it is checked

- `pack.py --selftest`: every room has a line in routes.md; every script a room names exists;
  descriptions stay under 330 characters; the zip build is repeatable.
- Routing bench: one realistic request per skill or room; counts how often the right playbook opens.
- Hard quality bench: 20 tasks with exact answers checked by code (sums, loans, dates, counting, a needle in a
  2,500-line log, subtle bugs, false premises, strict formats), bare Sonnet vs ghm.
