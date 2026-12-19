<!-- rank 23; operator transposon (L2); generation 2; parents: deck:base/cli.py x draaritor; roots: deck:base/cli.py, piece:dusk.leaks, skill:crystallize; fitness 0.3051 = novelty 0.588 x heredity 0.419 x (0.6 + density 0.475) x (1 + outcross 0.15) -->
# dusk
"""deck: the command line. `deck help` lists everything; every command prints a few lines at most."""
GUIDE = """DECK GUIDE for Claude sessions (and any LLM): Deck is the control panel. Use it instead of reading files to
learn where things stand, and instead of your own memory to say what you did.
## grafted scion from piece:dusk.leaks
The hook itself is dusk_leaks.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.
dusk.leaks: lists the background processes a session left running when it ends. Lists only.
1. Start: read the brief (given at session start; again: deck brief). It names the ACTIVE task and its next step.
Work only on that task, only inside its paths. If you are HELD, do no work: say so in one line.
2. Work the steps: deck next shows the next step. A step with a string: deck next --go runs it and ticks it.
A step you did by hand: deck step-done N. Missing step: deck step ID TEXT.
3. Say what happened: deck log TEXT (short, one line, for every session to see).
4. Before you stop: deck handoff TEXT (what changed, what is left). The next session's brief starts there.
5. Remember across sessions: deck note KEY TEXT, deck recall WORDS, deck get KEY. Deck learns from what you open:
a note you `deck get` ranks higher next time; one shown and never opened sinks. Revise a note under its key
(the old text is kept). A done task becomes episode-ID, recalled by the next task like it. Matching notes reach
you at a prompt on their own, never twice.
6. Commands: deck strings, then deck run NAME. A confirm string or a desktop string is queued for the user; that is fine.
7. Whole picture: deck board (--json for data). New work you found: deck task add TITLE [--flow NAME] (the user starts it).
8. One deep-work slot: only one session at a time may edit, write or move git history. If a pre-tool check says
another session holds the slot, do shallow work (read, search, plan) or end your turn; Deck passes the slot at
each end of turn. Done with deep work early: deck yield. Instructions from the user reach you mid-response: do them.
9. Library: deck lib find WORDS [--kind K] lists skills, agents, hooks, strings, prompts, docs and more by name;
deck lib get NAME [PAGE] gives one in pages. Look it up instead of reading folders.
10. Code: deck graph find NAME (FILE.NAME works) gives symbol and file:line from every repo's code graph;
deck graph near NAME shows its callers and callees. Use these before grep. Brain's packs: deck packs WORDS.
