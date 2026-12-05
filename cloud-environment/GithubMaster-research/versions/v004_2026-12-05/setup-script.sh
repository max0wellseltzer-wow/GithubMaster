#!/bin/bash
# GithubMaster's cloud setup lives in git: loadout/cloudGHM.py (tools, plugins, git hooks, preset, graphify, twin check).
# It writes a receipt (.git/cloudGHM.json) the doctor reads. Never stops a session from starting.
export PATH="/root/.local/bin:/root/.cargo/bin:$PATH"
if [ -f GithubMaster/loadout/cloudGHM.py ]; then python3 -B GithubMaster/loadout/cloudGHM.py . || true; fi
# Every repo that carries its preset's limits in git (.claude/settings.cloud.json: brain, forge) gets them as its
# git-ignored local settings, with or without GithubMaster here.
for r in */; do
  r="${r%/}"
  if [ -f "$r/.claude/settings.cloud.json" ]; then cp "$r/.claude/settings.cloud.json" "$r/.claude/settings.local.json" || true; fi
done
# No GithubMaster: the folder the session starts in gets brain's limits, else forge's.
if [ ! -d GithubMaster ]; then
  for r in brain forge; do
    if [ -f "$r/.claude/settings.cloud.json" ]; then mkdir -p .claude && cp "$r/.claude/settings.cloud.json" .claude/settings.local.json || true; break; fi
  done
fi
exit 0
