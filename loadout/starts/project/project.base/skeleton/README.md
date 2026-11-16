# PROJNAME

PROJPURPOSE

Set up on PROJDATE from the project-kit preset (`C:/GithubMaster/loadout/starts/project/project.base`).

## Start here (every new session, human or AI)
1. This README: what it is and where things are.
2. `docs/60-plans/ACTIVE.md`: the one plan.
3. The newest file in `docs/80-sessions/handoffs/`: where things stand.

## Layout
| folder | holds |
|---|---|
| `src/PROJNAME/` | the code; its `README.md` names each file |
| `tests/` | `test_PROJNAME.py` (the check), `plants.py` (planted bugs it must catch), `tests.json` (the register) |
| `tools/` | scripts that are not the product |
| `config/` | settings; `do-not-edit.txt` lists what no session may edit |
| `data/` | `raw/` and `derived/` (not in git), `results/` (kept output, one folder per target) |
| `docs/` | everything written, numbered by kind (`docs/README.md` is the map) |
| `scratch/` | the messy place: anything, any name, no rules |

## Commands
```
python -I -B src/PROJNAME/PROJNAME.py         # run it
python -I -B tests/test_PROJNAME.py           # prints PROJUPPER TESTS PASS, or the failures and exit 1
python -I -B tests/plants.py                  # plants each bug in a copy; each must turn the tests red
```
