# lean-bone: the pick for long, multi-session and multi-project work (GithubMaster side)

Max, 2026-12-06: "I need the best preset for long context intensive multisession projects and multi project
sessions" -> race -> "that works, implement it" -> "save it in a must do folder for deck AND githubmaster".
Deck side: `deck-admin-agent.md` (beside this file).

## The measurement
Opus, `CLAUDE_CODE_EFFORT_LEVEL=medium` for every arm; 10 arms; 2 rounds of 4 exams (wide-resume, long-cloud,
compact, and a new multi-project exam `twin`: one session, forge/ + ember/). About $176. Full page, tables and the
ranker: `max0wellseltzer-wow/ember`, `docs/04-presets.md` and `exams/ghm-multiproject/`.

| preset | right | $ per right | vs bare |
|---|---|---|---|
| lean-bone | 8/8 | 1.97 | 1.25x |
| lean-skeleton | 8/8 | 2.05 | 1.20x |
| lean-long | 8/8 | 2.08 | 1.19x |
| lean-lang | 8/8 | 2.33 | 1.06x |
| lean-deep | 8/8 | 2.40 | 1.03x |
| bare | 8/8 | 2.46 | 1.00x |
| solo-recall | 8/8 | 2.48 | 0.99x |
| deep-read | 8/8 | 2.55 | 0.97x |
| x-apex (effort medium) | 4/8 | 3.18 | 0.78x |
| ship-guarded | 2/8 | 8.53 | 0.29x |

n = 2 per cell: the top three tie within noise; their lead over bare and 8/8 right are the solid part.

## To do here
1. `loadout/presets/use/lean-bone.json`: write the race into its `measured` (it says "not measured" for this work).
2. `preset-picker` skill: add rows "long, multi-session or multi-project work on Opus -> lean-bone" and
   "an automated workflow that is already built (Deck run mode) -> lean-bone".
3. Bench rows: the race's rows are in a local `workshop/bench/usage.txt` of the session that ran it; they were not
   committed (the session could not push here then). Re-run or import if the record matters.
4. Bugs found during the race:
   - `guards/layout/guard.py` reads the shell redirect `2>&1` as a new file `forge/&1` and refuses the command.
   - `benchGHM.py --arm <preset>@<KEY>=<value>`: one path does not strip the `@` and reports "no file under
     loadout/presets" (the sheet stops). Workaround used: a local preset copy.
   - ship-guarded's commit gate needs `git config core.hooksPath` set; in a fresh cloud copy it is not, so every
     exam refuses before work unless `--no-preflight`.
5. ship-guarded on multi-project work: its layout guard refuses new top-level files in a workspace it does not know
   (blocked `twins.py`). Say so in its `for`, or let the guard learn a workspace's layout.
