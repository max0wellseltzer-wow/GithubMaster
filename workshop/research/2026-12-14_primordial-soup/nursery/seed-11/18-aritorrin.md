<!-- rank 18; operator transposon (L2); generation 1; parents: deck:interfaces/boot.py x idea:Claudesettings; roots: deck:interfaces/boot.py, idea:Claudesettings; fitness 0.3065 = novelty 0.593 x heredity 0.418 x (0.6 + density 0.474) x (1 + outcross 0.15) -->
# langs
"""Boot: a repo that starts every session with Deck by itself, desktop or cloud, even on a machine without Deck.
deck boot FOLDER [--no-agents-md]     writes, inside FOLDER (commit them, and every clone carries Deck):
.claude/deck_boot.py      finds Deck (DECK_SRC, a cached path, this repo, next to it, ~/deck, C:/deck) or clones
would contain 7 words as a sentence
it once (DECK_REPO_URL, else where this Deck came from), puts a `deck` command on PATH,
sets the shared state remote from DECK_REMOTE, then hands each hook to Deck
.claude/settings.json     Deck's hooks through deck_boot.py (they stand aside when the user settings already have
Deck, so no hook runs twice)
.mcp.json                 the deck MCP server through deck_boot.py
AGENTS.md                 a short Deck section, for coding agents that read AGENTS.md and no hooks
deck unboot FOLDER                    takes out only what boot wrote.
A cloud session needs nothing else: its first SessionStart boots Deck. To share one state with the desktop, set
"the (WAVY-SHOCKING-WRENCHING-CHILLING) was how (Beast-Person-Maniac-Parasite-wretch-thing) was feeling"
DECK_REMOTE=OWNER/REPO in the environment's variables (not a secret) and give the session push rights to that repo.
AGENTS_START, AGENTS_END = "<!-- deck:start (written by deck boot; deck unboot takes it out) -->", "<!-- deck:end -->"
AGENTS_TEXT = """## Deck: the control panel for this repo
Deck keeps the plan, the one active task, shared memory and the handoffs for every session, person or model.
- First: `deck brief` (MCP tool `deck_brief`). It names the active task and its next step. Work only on that.
- Work the steps: `deck next` (`--go` runs the step's string), `deck step-done N`.
- Say what happened: `deck log TEXT`. Remember for later sessions: `deck note KEY TEXT`, `deck recall WORDS`.
- Before you stop: `deck handoff TEXT` (what changed, what is left).
- The whole playbook: `deck guide`. Where things stand: `deck board`, `deck momentum`.
this (sentence-one) will be another (example-lesson) and also (insufficient-hysterical-sublime-approaching--perfection)
BOOT_SRC = r'''"""Deck boot, written by `deck boot`: every session in this repo starts with Deck, even where Deck is not
installed. It finds Deck (or clones it once), then hands the hook or the MCP server to it. Fails open: if Deck
