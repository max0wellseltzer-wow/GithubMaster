# repo-kit — the tool setup around a repo

**Use this** for a repo that already exists: it gives it the tools and guards, not a layout. To start a brand-new
coding project from an empty folder, use `../project-kit/` (it runs this preset as its last step).
Moved here on 2026-11-14 from `C:/brain/repo-kit/` (Max's word); this is now the only copy. Its history is in
the brain repo's git.

```
python C:/GithubMaster/kits/repokit/repokit.base/setup_repo.py C:/<repo> --templates <dir> --new-notes <dir> [--hide <dir> ...] [--check "<command>" ...] [--no-graph]
```
Paths after the repo are relative to it. `--check` is a command that must pass before a session may finish
(repeatable). Safe to re-run. It does not commit or push.

**`rule_guard.py`** (Max, 2026-11-14) is installed in every repo this sets up. It costs no tokens while nothing is
wrong: no model, no output. A `CLAUDE.md`-type file is Max's to write, never a session's: the editing tools are
refused one, and one already there when the session starts is protected. At the end of each reply it compares
each path in `config/do-not-edit.txt` (as the list stood at session start), plus the list,
`.claude/settings.json`, the hook itself and any rule file, with the session-start snapshot. A change or a new
rule file, by any route, blocks the reply once and makes the session list it for Max. Nothing is ever moved,
restored or deleted: the hook cannot tell a session's change from Max's own. Its limits are in its docstring. To add it alone to a repo: `python C:/GithubMaster/guards/rules/rules.base/rule_guard.py --install C:/<repo>`.

## From `C:/brain/repo-kit/README.md` (2026-11-14)

The one setup every repo made from the original Autotrade gets (Max, 2026-11-13): Obsidian vault settings and note
templates, graphify (code graph, git hooks, MCP server for Claude sessions), and `.claude/settings.json` with deny
rules for what can't be taken back (reading secrets, force push, branch deletion, discarding work) plus, where a repo
names `--check` commands, a session-end hook that exits 2 until they pass.

How each repo was set up (run from `C:/brain`, before the move; today use the full path above):

| repo | command |
|---|---|
| autotrade.3 | `python repo-kit/setup_repo.py C:/Autotrade.3 --templates docs/00-templates --new-notes docs/70-research/ideas --hide src --hide tests --hide tools --hide data --check "python -B tools/check.py"` |
| autotrade.2 | `python repo-kit/setup_repo.py C:/autotrade.2 --templates docs/00-templates --new-notes docs/70-research/ideas --hide src --hide tests --hide tools --hide data --check "python tools/filing_check.py" --check "python -m pytest -q"` |
| brain | `python repo-kit/setup_repo.py C:/brain --templates templates --new-notes brain/ideas --hide brain/library --hide brain/_archive --hide repo-kit` |
| assay | `python repo-kit/setup_repo.py C:/assay --templates docs/templates --new-notes docs/ideas --hide results --hide plugins --check "python -I -B assay/test_assay.py"` |

Every repo also gets the token savers (`session_guard.py`, copied to `.claude/hooks/`): at session start it prints
three tips, the root `README.md` and the newest handoff note, so a session has read them without a tool call; and
it refuses to read a file over 40 KB whole. A repo that has its own hook for session start or for reading (as
autotrade.2 does, in `tools/guard.py`) keeps its own. A re-run keeps a repo's own hooks and its `model` setting.

By hand afterwards: open the folder as a vault in Obsidian, install Dataview and Obsidian Git, and accept the
"graphify" MCP server the first time Claude Code opens there.
