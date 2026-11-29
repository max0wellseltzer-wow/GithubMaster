#!/bin/bash
# The two programs GithubMaster's pieces run: graphify (code graph, with its MCP server) and rtk (shortens command output).
# Each line never stops a session from starting.
export PATH="/root/.local/bin:/root/.cargo/bin:$PATH"
uv tool install --force 'graphifyy[mcp]' || true
command -v rtk >/dev/null || cargo install --git https://github.com/rtk-ai/rtk --locked rtk || true
# The caveman plugin's files (ticket 22). Install switches it on for every session; switch it off at user level:
# only the lean-talk preset turns it on, in the repos it is applied to (the default, sure-quality, keeps it off).
(claude plugin marketplace add JuliusBrussee/caveman && claude plugin install caveman@caveman && claude plugin disable caveman@caveman --scope user) || true
if [ -d GithubMaster ]; then git -C GithubMaster config core.hooksPath .githooks || true; fi
# Git stores the hooks as mode 644, so on Linux git skipped the gate on every commit. Make them run; ignore modes.
if [ -d GithubMaster ]; then (chmod +x GithubMaster/.githooks/* && git -C GithubMaster config core.fileMode false) || true; fi
# Generated, never committed: hidden in this clone's own exclude file (the repo's files are not touched).
if [ -d GithubMaster ]; then printf '%s\n' graphify-out/ __pycache__/ .claude/worktrees/ >> GithubMaster/.git/info/exclude || true; fi
# The preset: sure-quality (lean-long + three quality steps; Max, 2026-11-29: the new default instead of lean-long);
# lean-long if it is missing. Presets live in presets/use/.
P=lean-long; [ -f GithubMaster/loadout/presets/use/sure-quality.json ] && P=sure-quality
if [ -d GithubMaster ]; then (cd GithubMaster && python3 -B loadout/presets/presetGHM.py apply $P . --local) || true; fi
# The preset rewrites the tracked .claude/preset.md with the preset's steps; this clone's copy is not a change to commit.
if [ -d GithubMaster ]; then git -C GithubMaster update-index --skip-worktree .claude/preset.md || true; fi
# A session with several repos starts in the folder that holds them, and loads hooks only from there.
if [ -d GithubMaster ]; then python3 -B GithubMaster/loadout/presets/presetGHM.py apply $P . --local || true; fi
# graphify's MCP server for every repo here (local scope, Linux paths; builds missing graphs, brain ~75 s). Kits moved to kits/find/.
G=GithubMaster/loadout/kits/find/graphify/graphify.cloud/install.py
if [ -f "$G" ]; then python3 -B "$G" . --build || true; fi
exit 0
