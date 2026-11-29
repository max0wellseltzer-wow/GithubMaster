# repo-kit

The one setup every repo made from the original Autotrade gets (Max, 2026-11-13): Obsidian vault settings and note
templates, graphify (code graph, git hooks, MCP server for Claude sessions), and `.claude/settings.json` with deny
rules for what can't be taken back (reading secrets, force push, branch deletion, discarding work) plus, where a repo
names `--check` commands, a session-end hook that exits 2 until they pass. Change the setup here, then re-run it on
every repo below so they stay the same.

| repo | command |
|---|---|
| autotrade.2 | `python repo-kit/setup_repo.py C:/autotrade.2 --templates docs/00-templates --new-notes docs/70-research/ideas --hide src --hide tests --hide tools --hide data --check "python tools/filing_check.py" --check "python -m pytest -q"` |
| brain | `python repo-kit/setup_repo.py C:/brain --templates templates --new-notes brain/ideas --hide brain/library --hide brain/_archive --hide repo-kit` |

Every repo also gets the token savers (`session_guard.py`, copied to `.claude/hooks/`): at session start it prints
three tips, the root `README.md` and the newest handoff note, so a session has read them without a tool call; and
it refuses to read a file over 40 KB whole. A repo that has its own hook for session start or for reading (as
autotrade.2 does, in `tools/guard.py`) keeps its own. A re-run keeps a repo's own hooks and its `model` setting.

A new repo: add its row, run it, commit. By hand afterwards: open the folder as a vault in Obsidian, install
Dataview and Obsidian Git, and accept the "graphify" MCP server the first time Claude Code opens there.
