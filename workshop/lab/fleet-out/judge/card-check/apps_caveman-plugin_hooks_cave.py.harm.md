The only proposed change is a new text for one table row in `apps/caveman-plugin/README.md:48`. Applied as written, it would break nothing I could find. No code changes, and nothing I read loads that README.

## What the change touches
- The report's only concrete edit is the "Suggested replacement entry" (report line 32). It would replace the `hooks/cave.py` row at `apps/caveman-plugin/README.md:48`.
- The "talk normally" point (report line 29) names a gap but suggests no edit. The code does accept that phrase (`cave.py:35`), and the README's off list leaves it out (`README.md:33`).

## Callers checked
- `cave.py` never reads the README. Its selftest reads `skills/caveman/SKILL.md`, `skills/*/SKILL.md`, `hooks/hooks.json` and `.claude-plugin/plugin.json` (`cave.py:65`, `cave.py:181-188`, `cave.py:193`). Changing the README cannot make `CAVE PLUGIN OK` fail.
- `hooks.json` runs `--start`, `--prompt` and `--sub` (`hooks.json:9,20,31`). The new row keeps all three flag names.
- The new row has no `|` inside it, so the table's columns stay intact.
- `workshop/bench/benchGHM.py --selftests` runs the plugin selftest (`README.md:60-61`). NOT CHECKED: whether it, or any doc or card linter, also reads README rows (for example, to check that backticked paths exist). If such a check exists, `$CLAUDE_PLUGIN_DATA/state.json` in backticks is not a real repo path and might be flagged.

## Is the new row accurate? (a wrong row would be the only thing that "breaks")
- The start behaviour is right: the rules from SKILL.md, `RESUMED` on a resume, `OFF_START` when caveman is off (`cave.py:113`, `cave.py:57-58`, `cave.py:63-66`).
- The steps line is right: it is given even with caveman off, unless `GHM_STEPS=off` (`cave.py:126-127`).
- `--sub` "tells a helper to report in fragments" is right (`cave.py:55-56`, `cave.py:111`).
- `GHM_CAVE=off` is right (`cave.py:83-84`). So is the failing hook printing only a `systemMessage` (`cave.py:211-212`).
- One claim is slightly incomplete. "The reminder when caveman is on" leaves out that the reminder is also skipped after a switch or status line (`cave.py:124`). The report's own point 2 says this, but the new row doesn't.
- Every name in the symbol list exists: `rules` (63), `store` (69), `load` (73), `mode` (82), `set_mode` (88), `status` (100), `answer` (107), `selftest` (134), `main` (201), the constants (46-60) and the patterns (35-44). Listing them in the README adds a list that has to be updated whenever the code is renamed. That is a maintenance cost, not a break.
- Small factual slip, which doesn't affect the change: the report cites the `GHM_CAVE=off` line as `README.md:38` and the rules row as `README.md:45`. Both line numbers are correct, but these are lines in `apps/caveman-plugin/README.md`, not the root `README.md`.

VERDICT: 4 keep
