# project-kit — start a new coding project

**Use this** when the folder is empty and the project does not exist yet. It lays out the whole repo (what it is,
where things go, how tests run, how a session hands off), then runs `C:/GithubMaster/kits/repokit/repokit.base/` for the tools.
**Use `C:/GithubMaster/kits/repokit/repokit.base/` instead** for a repo that already exists, or after changing repo-kit, to re-apply the tools.

```
python C:/GithubMaster/starts/project/project.base/new_project.py C:/<folder> --purpose "<one sentence: what it is>"
```
Options: `--name <pkg>` (Python package name; default the folder's name), `--no-graph` (skip graphify).
It refuses a folder that is not empty. It runs `git init`; it does not commit, push or make a GitHub repo.

## What a new project gets
| from | what |
|---|---|
| `skeleton/` (this preset) | `README.md` (what it is, read order; no `CLAUDE.md`: only Max writes one); `src/<pkg>/` with a starter file; `tests/test_<pkg>.py` (prints `<PKG> TESTS PASS`), `tests/plants.py` (plants bugs in a copy; each must turn the tests red), `tests/tests.json` (the register); `tools/`, `config/` (`do-not-edit.txt`, `allowed-new.txt`), `data/` (`raw/`, `derived/` not in git; `results/<target>/` kept), `scratch/`; `docs/` numbered by kind with the one plan (`60-plans/ACTIVE.md`), decisions index, `20-how-to/new-file.md`, and a first handoff |
| `kits/repokit/repokit.base/setup_repo.py` | Obsidian vault and note templates in `docs/00-templates/`, graphify, `.claude/settings.json` deny rules, the session guard (prints README and newest handoff at start; refuses new files outside the layout and edits to `config/do-not-edit.txt` paths), the session-end hook that runs `tests/test_<pkg>.py`, and `rule_guard.py` (sessions cannot write a `CLAUDE.md`-type file; protected files checked at every session end) |

## Where it comes from
- Layout and docs folders: `C:/autotrade.2` (made with repo-kit), and the managed `C:/Program Files/ClaudeCode/CLAUDE.md` table "How a repo set up from the preset is organised".
- Tests as one standard-library script printing PASS, mutation `plants.py`, a `tests.json` register, predictions
  written before the first run, and kept results per target: `C:/assay` and `C:/collate`.

Placeholders in `skeleton/` (in text and file names): `PROJNAME`, `PROJUPPER`, `PROJPURPOSE`, `PROJDATE`, `PROJTIME`,
`PROJSTAMP`. Change a project's starting shape by editing `skeleton/`.

By hand afterwards (as for repo-kit): open the folder as a vault in Obsidian, install Dataview and Obsidian Git, and
accept the "graphify" MCP server the first time Claude Code opens there.
