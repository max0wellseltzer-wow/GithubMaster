#!/bin/bash
# GithubMaster's cloud setup lives in git: loadout/cloudGHM.py (graphify, rtk, git hooks, preset into the start
# folder, user-level everywhere hook, ghm shim). It writes a receipt the doctor reads. Never stops a session.
export PATH="/root/.local/bin:/root/.cargo/bin:$PATH"
G=$(ls -d GithubMaster githubmaster 2>/dev/null | head -1)
if [ -n "$G" ] && [ -f "$G/loadout/cloudGHM.py" ]; then python3 -B "$G/loadout/cloudGHM.py" . || true; fi
# Repos that carry their preset's limits in git (.claude/settings.cloud.json) get them as git-ignored local settings.
for r in */; do
  r="${r%/}"
  if [ -f "$r/.claude/settings.cloud.json" ]; then cp "$r/.claude/settings.cloud.json" "$r/.claude/settings.local.json" || true; fi
done
# graphify's rebuild after each commit, in every repo that has a graph and no such hook yet (.git/hooks is not
# cloned). A repo whose hooks git tracks (GithubMaster's .githooks) has them already: installing again would pin
# this container's Python into tracked files.
for r in */; do
  [ -d "$r/.git" ] && [ -d "$r/graphify-out" ] && command -v graphify >/dev/null 2>&1 || continue
  hp=$(git -C "$r" rev-parse --git-path hooks 2>/dev/null); case "$hp" in /*) ;; *) hp="$r$hp";; esac
  grep -qs graphify "$hp/post-commit" || (cd "$r" && graphify hook install >/dev/null 2>&1) || true
done
# Deck in every session, any folder (only if the deck repo is in this environment).
if [ -f deck/install-deck.sh ]; then sh deck/install-deck.sh || true; fi
exit 0
