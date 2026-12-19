I couldn't do the repo-wide search you asked for. This session only has a file-read tool, with no Grep and no way to list folders, so I couldn't search for callers in hooks, settings or `.md` commands. Below is what I could confirm by reading files directly.

## What the file defines

`loadout/checks/claims/claims.answers/install.py` defines one function and no classes:

| Name | Kind | Line |
|---|---|---|
| `install(repo)` | function | install.py:18 |

The other top-level names are `HERE` (install.py:13) and the import of `settings_merge` (install.py:15). Neither is a function or class.

## Users of `install`

- **Its own file:** `__main__` calls it at install.py:23 when the script is run as `python …/install.py <repo>` (the usage line is install.py:3). That is only the script running its own code, not an outside user.
- **Loading it by path:** `loadout/settings_merge.py` has two helpers built for this. `find_piece(name)` looks for a folder named after a piece that holds an `install.py` (settings_merge.py:182-193). `piece(path)` imports that file "so one installer can call another's install()" (settings_merge.py:196-197). A caller would probably refer to it as `"claims.answers"`, not `install`, so a search for the function name would miss it. But `settings_merge.py` (all 511 lines read) never calls `.install(` itself. Its `__main__` only handles `--limits` and `--selftest` (settings_merge.py:507-510). It provides the way to call `install`, but it isn't a caller.
- **A README next to the piece:** `loadout/checks/claims/claims.answers/README.md` does not exist (the read failed).

## Searches I could not run (all NOT CHECKED)

1. `install` / `def install` / `.install(` across the repo, for Python callers outside install.py. NOT CHECKED.
2. `claims.answers` and `claims_answers` across the repo, which would also find stack lists, `applyGHM.py`, other installers calling `piece(...)` / `find_piece(...)`, and `.md` commands. NOT CHECKED.
3. `claims.answers/install.py` in `.claude/settings.json` and other hook config files. NOT CHECKED.
4. A test file for this installer (for example `test_install.py` or a `--selftest` somewhere). NOT CHECKED, so I can't say whether only a test uses it.

## Conclusion

I can't say whether `install` has no users. The only call I confirmed is its own `__main__` (install.py:23). Other users would most likely come from searches 1 and 2, and those may show the piece being loaded by name through `find_piece` / `piece`. That would count as a real user even though no line spells out `install(`. Running those four searches is the next step.
