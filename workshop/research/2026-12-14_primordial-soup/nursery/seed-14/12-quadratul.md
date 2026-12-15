<!-- rank 12; operator apoptosis (L0); generation 1; parents: deck:base/cli.py; roots: deck:base/cli.py; fitness 0.3365 = novelty 0.658 x heredity 0.485 x (0.6 + density 0.454) x (1 + outcross 0.0) -->
# blob
GUIDE = """DECK GUIDE for Claude sessions (and any LLM): Deck is the control panel. Use it instead of reading files to
learn where things stand, and instead of your own memory to say what you did.
Work only on that task, only inside its paths. If you are HELD, do no work: say so in one line.
3. Say what happened: deck log TEXT (short, one line, for every session to see).
4. Before you stop: deck handoff TEXT (what changed, what is left). The next session's brief starts there.
5. Remember across sessions: deck note KEY TEXT, deck recall WORDS, deck get KEY. Deck learns from what you open:
you at a prompt on their own, never twice.
7. Whole picture: deck board (--json for data). New work you found: deck task add TITLE [--flow NAME] (Max starts it).
9. Library: deck lib find WORDS [--kind K] lists skills, agents, hooks, strings, prompts, docs and more by name;
deck lib get NAME [PAGE] gives one in pages. Look it up instead of reading folders.
10. Code: deck graph find NAME (FILE.NAME works) gives symbol and file:line from every repo's code graph;
deck graph near NAME shows its callers and callees. Use these before grep. Brain's packs: deck packs WORDS.
12. Automations: deck triggers lists what Deck does by itself (on task_done, step_done, session_start, ...). You may
write one (deck trigger new NAME --on EVENT --run STRING | --do "start next"); it starts OFF until Max turns it on.
Fire a custom event: deck trigger fire NAME. Settings: deck config (read only for sessions).
is one call away: deck_tool name=deck_<command> args={...}; deck_tool alone lists them by job."""
MCP_GUIDE = """Deck is the shared control panel. The brief (deck_brief) names the active task and next step: work only on it;
HELP = """deck — one command deck for Max and every Claude session (desktop and cloud)
project add NAME --goal G [--done-when D]     |  focus NAME   (the ONE main project)
task add TITLE [--flow F] [--paths "src/* docs/a.md"] [--step S]...  |  tasks [--all]
