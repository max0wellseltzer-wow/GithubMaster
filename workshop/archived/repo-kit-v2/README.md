# repo-kit-v2 — repo-kit as of brain commit `c9a7aa8` (2026-11-13 23:20)

Lineage: v1 `6414e4f` (session-end check only, no guard) → **v2 `c9a7aa8`** (adds `session_guard.py`: start-up
reading and the 40 KB read limit) → v3 `5755a93`, now `../../in-use/repo-kit/` (the guard also refuses new files
outside the layout and edits to `config/do-not-edit.txt` paths). Extracted unchanged by `git archive c9a7aa8`.
Still running in: brain and assay (this guard and this stop hook), autotrade.2 (this stop hook; its own guard).

```
python C:/GithubMaster/presets/archived/repo-kit-v2/setup_repo.py C:/<repo> --templates <dir> --new-notes <dir> [--hide <dir> ...] [--check "<command>" ...] [--no-graph]
```

## Its README at the time (commands were run from `C:/brain`)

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
| assay | `python repo-kit/setup_repo.py C:/assay --templates docs/templates --new-notes docs/ideas --hide results --hide plugins --check "python -I -B assay/test_assay.py"` |

Every repo also gets the token savers (`session_guard.py`, copied to `.claude/hooks/`): at session start it prints
three tips, the root `README.md` and the newest handoff note, so a session has read them without a tool call; and
it refuses to read a file over 40 KB whole. A repo that has its own hook for session start or for reading (as
autotrade.2 does, in `tools/guard.py`) keeps its own. A re-run keeps a repo's own hooks and its `model` setting.

A new repo: add its row, run it, commit. By hand afterwards: open the folder as a vault in Obsidian, install
Dataview and Obsidian Git, and accept the "graphify" MCP server the first time Claude Code opens there.
