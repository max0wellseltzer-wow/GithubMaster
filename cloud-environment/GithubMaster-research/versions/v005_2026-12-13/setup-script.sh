#!/bin/bash
# GithubMaster's cloud setup lives in git: loadout/cloudGHM.py (tools, plugins, git hooks, preset, graphify, twin check).
# It writes a receipt (.git/cloudGHM.json) the doctor reads. Never stops a session from starting.
export PATH="/root/.local/bin:/root/.cargo/bin:$PATH"
# rtk and graphify in every session, with or without GithubMaster (Max: both are needed). rtk's installer is given
# its version: GitHub's API, which it asks otherwise, is refused from cloud sessions.
if ! command -v rtk >/dev/null 2>&1; then
  v=$(git ls-remote --tags --refs https://github.com/rtk-ai/rtk 2>/dev/null | awk -F/ '{print $3}' | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | sort -V | tail -1)
  if [ -n "$v" ]; then curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh | RTK_VERSION="$v" sh || true; fi
fi
command -v graphify >/dev/null 2>&1 || uv tool install 'graphifyy[mcp]' || true
G=$(ls -d GithubMaster githubmaster 2>/dev/null | head -1)
if [ -n "$G" ] && [ -f "$G/loadout/cloudGHM.py" ]; then python3 -B "$G/loadout/cloudGHM.py" . || true; fi
# Every repo that carries its preset's limits in git (.claude/settings.cloud.json: brain, forge) gets them as its
# git-ignored local settings, with or without GithubMaster here.
for r in */; do
  r="${r%/}"
  if [ -f "$r/.claude/settings.cloud.json" ]; then cp "$r/.claude/settings.cloud.json" "$r/.claude/settings.local.json" || true; fi
done
# No GithubMaster: the folder the session starts in gets brain's limits, else forge's.
if [ -z "$G" ]; then
  for r in brain forge; do
    if [ -f "$r/.claude/settings.cloud.json" ]; then mkdir -p .claude && cp "$r/.claude/settings.cloud.json" .claude/settings.local.json || true; break; fi
  done
fi
# Deck in every session, any folder: user-level hooks + MCP (needs the deck repo on this environment).
if [ -f deck/install-deck.sh ]; then sh deck/install-deck.sh || true; fi
exit 0
