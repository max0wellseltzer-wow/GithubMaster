#!/bin/sh
# macOS / Linux: install Deck as a tool for every new Claude session, in any folder: its MCP server only, no hooks
# (Max, 2026-12-17: a session uses Deck when a task needs it). Deck's hooks too: DECK_HOOKS=1 sh install-deck.sh
# Cloud environments: run this from the setup script (it skips nothing it needs; safe to run twice).
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python)
"$PY" -m pip install --user -e . 2>/dev/null || "$PY" -m pip install --user --break-system-packages -e .
if [ "${DECK_HOOKS:-}" = "1" ]; then "$PY" -m deck install --everywhere; else "$PY" -m deck install --tools; fi
# Shared state with the desktop: set DECK_REMOTE=OWNER/REPO in the environment (not a secret) and it is set up here.
if [ -n "$DECK_REMOTE" ]; then "$PY" -m deck remote set "$DECK_REMOTE" || true; fi
