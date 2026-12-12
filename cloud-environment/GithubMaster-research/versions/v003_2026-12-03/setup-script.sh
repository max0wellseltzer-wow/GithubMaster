#!/bin/bash
# GithubMaster's cloud setup lives in git: loadout/cloudGHM.py (tools, plugins, git hooks, preset, graphify, twin check).
# It writes a receipt (.git/cloudGHM.json) the doctor reads. Never stops a session from starting.
export PATH="/root/.local/bin:/root/.cargo/bin:$PATH"
if [ -f GithubMaster/loadout/cloudGHM.py ]; then python3 -B GithubMaster/loadout/cloudGHM.py . || true; fi
exit 0
