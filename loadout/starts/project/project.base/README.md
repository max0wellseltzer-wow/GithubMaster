# project-kit — start a new coding project

**Use this** when the folder is empty and the project does not exist yet. It lays out the whole repo (what it is,
where things go, how tests run, how a session hands off), then installs the guards and kits named in `PIECES` in `new_project.py`.

```
python C:/GithubMaster/loadout/starts/project/project.base/new_project.py C:/<folder> --purpose "<one sentence: what it is>"
```
Options: `--name <pkg>` (Python package name; default the folder's name), `--no-graph` (skip graphify).
It refuses a folder that is not empty. It runs `git init`; it does not commit, push or make a GitHub repo.

## What a new project gets
| from | what |
|---|---|
| `skeleton/` (this preset) | `README.md` (what it is, read order; no `CLAUDE.md`: only Max writes one); `src/<pkg>/` with a starter file; `tests/test_<pkg>.py` (prints `<PKG> TESTS PASS`), `tests/plants.py` (plants bugs in a copy; each must turn the tests red), `tests/tests.json` (the register); `tools/`, `config/` (`do-not-edit.txt`, `allowed-new.txt`), `data/` (`raw/`, `derived/` not in git; `results/<target>/` kept), `scratch/`; `docs/` numbered by kind with the one plan (`60-plans/ACTIVE.md`), decisions index, `20-how-to/new-file.md`, and a first handoff |
| `PIECES` in `new_project.py` | `guards/layout/layout.repokit`, `checks/gate/gate.base` (runs `tests/test_<pkg>.py` before a session ends), `checks/sweep/sweep.repokit`, `guards/rules/rules.base`, `kits/deny/deny.base`, `kits/templates/templates.base` (into `docs/00-templates/`), `kits/obsidian/obsidian.base`, `kits/graphify/graphify.base`, `guards/dupes/dupes.graph`, `checks/dupes/dupes.clones`, `checks/rebuild/rebuild.island` |

## Where it comes from
- Layout and docs folders: `C:/autotrade.2` (made with repo-kit), and the managed `C:/Program Files/ClaudeCode/CLAUDE.md` table "How a repo set up from the preset is organised".
- Tests as one standard-library script printing PASS, mutation `plants.py`, a `tests.json` register, predictions
  written before the first run, and kept results per target: `C:/assay` and `C:/collate`.

Placeholders in `skeleton/` (in text and file names): `PROJNAME`, `PROJUPPER`, `PROJPURPOSE`, `PROJDATE`, `PROJTIME`,
`PROJSTAMP`. Change a project's starting shape by editing `skeleton/`.

By hand afterwards: open the folder as a vault in Obsidian, install Dataview and Obsidian Git, and
accept the "graphify" MCP server the first time Claude Code opens there.
