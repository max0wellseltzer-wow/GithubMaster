# GHM Jr architecture (v3.3): a usage saver with a door and rooms

GHM Jr is not a small copy of GithubMaster. GHM is built for Claude Code: hooks, a repo, a bench, many sessions.
A free claude.ai account has none of that. It has a chat, Sonnet, a Python sandbox, Memory, 5 Projects, 1 custom
connector, and a usage limit that every message eats into. GHM Jr is laid out for that.

## What a free account pays for, and what it lacks

| Fact (free plan) | What it means for the layout |
|---|---|
| Every installed skill's description is sent with every message | Install few skills. Measured standing cost: 73 skills = +2,633 tokens per message; 7 skills = +338 |
| Claude seldom picks a skill by itself when many are installed (1/80) | One front door, switched on by starting a chat with "ghm" |
| Files inside a skill folder cost nothing until read | Put the playbooks there, as rooms opened on demand |
| Sonnet already answers easy one-shot questions well | Spend effort where it fails: arithmetic, counting, long pastes, claims, long chats |
| No hooks, no Claude Code | Rules live in text; checks run as sandbox scripts |
| Python sandbox, PyPI reachable | Do numbers and checks in code, never in prose; graphify for big uploads |
| Memory on, no chat search | Taste goes to Memory as one line; exact state lives in a file |
| 5 Projects; project files cached, count less | One Project per long goal, with a STATE.md that carries across chats (workspace room) |

## The parts

1. **Door: `ghm` skill (3.3 KB), the only skill, loaded only in a chat that starts with "ghm" (its one-line
   description is the whole standing cost).** Read only what applies: `packet.md` when a packet is due,
   `help.md` for help and doctor, `index.md` for any other command. Usage and
   memory rules only: note taste, canon and pieces made as they come up; count the user's messages and add the
   handoff packet at 8, 16, 24 or after about 30,000 characters of pastes; never reprint; never echo uploads;
   short by default. Quality rules were dropped: current Sonnet matched them in every test. The packet comes in
   the reply itself as a `ghm continue` block the user copies into a new chat (no extra turn).
2. **No second skill:** code-map was one until 3.2; 3.3 made it a room, so its description no longer rides in
   every chat.
3. **Rooms (39):** `skills/ghm/rooms/<name>/ROOM.md` plus their scripts. Picked from `index.md` (one line a
   room, under 3 KB); `routes.md` (long "use when" text, about 12 KB) is read only when two rooms tie. 3.2 moved
   38 unmeasured or overlapping rooms to `shelf/` (not shipped): fewer rooms route better and keep the index small.
4. **Tools:** stdlib or PyPI scripts inside the rooms (code-map's graphify map, scrub, seal, notes lint, page
   check, quote check, image cost...). They run in the chat's own sandbox. Six are ported from main GHM
   with no hook kit: tiers (confidence tags), instr_lines (instructions diet), flip and same_tests (test strength),
   provenance (lasting notes), repeats (what you keep re-sending, from a claude.ai export).
5. **Workspace:** a free Project with ghm switched on in its instructions and a STATE.md file (goal, next steps,
   settled decisions, dated facts, open asks, canon, pieces made), rewritten on "save state" and re-uploaded by the user.
6. **Memory of taste and made work, three layers, cheapest first:**
   - the packet's KEEP / CANON / MADE lines carry one project from chat to chat at no standing cost;
   - CANON.md (room canon, `canon.py` merge / check / packet) holds a big creative project in a Project file,
     cached, with old values kept as superseded and vague values flagged;
   - taste that spans all the user's work goes to claude.ai memory as one "ghm pref:" line (or a `Remember:`
     line the user sends), so every chat starts knowing it.

## Switches, from least to most effort

- per chat: start it with `ghm` (the default since 3.3: a one-question chat was about 24% dearer with ghm loaded, and
  only pasted handoffs save usage, so ghm loads only where a project needs them)
- every chat: `ghm always` (saves the memory line `At the start of every chat, load the ghm skill from ghm-free`;
  the default from v3 to 3.2: with the packet in the reply it used 31% fewer tokens on a 24-turn project)
- per goal: workspace room puts the same line in a Project's instructions

## How it is checked

- `pack.py --selftest`: every shipped room is in index.md and routes.md and nothing else is; every script a room
  names exists; room scripts' own selftests pass; descriptions stay under 330 characters; the numbers the docs
  state (rooms, door KB, version, headline saving) match the plugin; one eval folder; the zip build is repeatable.
- `evals/`: 23 eval cases, run by `bench_eval.py`, incl. creative handoff, taste capture, canon and the size trigger.
- `bench_count.py`: a 9-message headless chat; the packet must come at reply 8 only, with every planted fact.
- `bench_design.py`: real designs over three fresh chats, plugin vs none, checked by code and rendered (3 runs: 24/24 vs 22/24).
- Routing bench: one realistic request per skill or room; counts how often the right playbook opens.
- Hard quality bench: 20 tasks with exact answers checked by code (sums, loans, dates, counting, a needle in a
  2,500-line log, subtle bugs, false premises, strict formats), bare Sonnet vs ghm.
