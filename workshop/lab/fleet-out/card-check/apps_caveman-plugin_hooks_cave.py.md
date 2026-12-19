I found one index entry for this file: the "Files here" table at `apps/caveman-plugin/README.md:48`. Most of what it says matches the code. Nothing in it is wrong, but it leaves out several things.

**Limits of the search:** I had only a file reader, so I could not search the repo for the file name. I read these files: `README.md`, `apps/README.md`, `apps/caveman-plugin/README.md`, `apps/caveman-plugin/hooks/hooks.json`, and the first 357 of 951 lines of `.claude-plugin/marketplace.json`. I also tried `CLAUDE.md`, `CARDS.md`, `apps/caveman-plugin/hooks/CARDS.md` and `workshop/maps/CARDS.md`, and none of them exist. The repo's own "fractal cards" are kept in `graphify-out/fractal-cards.db`, which is a database, not a .md or .json file (`loadout/kits/find/fractal/fractal.base/install.py:8`). **NOT CHECKED:** whether any other .md or .json file mentions `cave.py`.

## The entry
`apps/caveman-plugin/README.md:48`: "`hooks/cave.py` | the hooks: `--start` (the rules at a start, /clear, compaction; one line on resume), `--prompt` (switches, reminder, steps and explain lines), `--sub` (a helper's report is cut)"

## Claims checked against the code
| Claim | Code | Verdict |
|---|---|---|
| `--start`: the rules at a start, /clear and compaction; one line on resume | `cave.py:113`: the whole rules unless `source == "resume"`, which gets `RESUMED` (`cave.py:58`) | Correct |
| `--prompt`: switches, reminder, steps and explain lines | `cave.py:115-130` | Correct |
| `--sub`: a helper's report is cut | `cave.py:111` and `cave.py:55-56`: the helper is told to write fragments. The hook doesn't cut anything itself | Loose wording, not wrong |
| Hooks wired as listed | `hooks.json:9,20,31` run `--start`, `--prompt` and `--sub` | Correct |

## What the entry leaves out
1. **Caveman off at a start:** the hook gives the one-line `OFF_START` instead of the rules (`cave.py:113`, `cave.py:57`).
2. **No reminder after a switch or status:** the reminder is only added when caveman is on and no switch or status line was written (`cave.py:124`).
3. **Steps line with caveman off:** it is still given (`cave.py:127`), unless `GHM_STEPS=off` (`cave.py:126`).
4. **Status:** a status prompt returns three status lines (`cave.py:122-123`, `cave.py:100-104`).
5. **`--selftest` mode:** missing from the entry (`cave.py:8`, `cave.py:202-203`). It is mentioned elsewhere in the same README, at `README.md:53`.
6. **Where on/off is stored:** each session's setting is saved in `$CLAUDE_PLUGIN_DATA/state.json`, else `~/.claude/caveman-ghm/state.json`, and kept for 30 days (`cave.py:33`, `cave.py:69-79`).
7. **`GHM_CAVE=off`:** turns caveman off everywhere (`cave.py:83-84`). This is mentioned at `README.md:38`, but not in the file's entry.
8. **Where the rules come from:** they are read from `skills/caveman/SKILL.md` at run time, with the frontmatter removed (`cave.py:63-66`). This is stated in the README's row at `README.md:45`, not in the `cave.py` row.
9. **A broken hook:** if the hook fails, it prints a `systemMessage` and nothing else, so it never blocks a prompt (`cave.py:211-212`).
10. **`--prompt` isn't actually checked:** any arguments other than `--start` or `--sub` are treated as a prompt event (`cave.py:204`).

## Smaller gap in the same README
The off phrases at `README.md:33` don't include "talk normally", although the code accepts it (`cave.py:35`).

## Suggested replacement entry
`hooks/cave.py` | the hooks, standard library only: `--start` (the rules from skills/caveman/SKILL.md at a start, /clear and compaction; one line on a resume; one "off" line when caveman is off), `--prompt` (on/off/status switches, saved per session in `$CLAUDE_PLUGIN_DATA/state.json`; the reminder when caveman is on; the steps line, even with caveman off, unless `GHM_STEPS=off`; the explain line), `--sub` (tells a helper to report in fragments), `--selftest`. `GHM_CAVE=off` turns it off everywhere; a failing hook prints only a systemMessage. Symbols: `rules`, `store`, `load`, `mode`, `set_mode`, `status`, `answer`, `selftest`, `main`; `REMIND`, `STEPS`, `EXPLAIN_LINE`, `SUB`, `OFF_START`, `RESUMED`, `BANNED`; patterns `OFF`, `ON`, `STATUS`, `HOW`, `EXPLAIN`.
