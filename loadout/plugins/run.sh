#!/bin/sh
# Runs a GithubMaster plugin's hook script with a Python 3 that works, on Windows (Git Bash, which Claude Code
# runs hooks in), macOS and Linux. Written by hand; pluginGHM.py build points every plugin hook here.
#
#   sh run.sh <python flags> <script> [args]    run the script (e.g. sh run.sh -S -B x.py --hook)
#   sh run.sh --check                           at session start: silent when a Python 3 works, else one line
#                                               telling the owner the install command for their system
#   sh run.sh --which                           print the Python it would use, or nothing
#
# Order: python3, python, then `py -3` (the Windows launcher). A python3 or python under WindowsApps may be the
# Store stub, which exists but only opens the Store: it is tried once and skipped when it does not run.
# A Python 2 is skipped. When none works a hook exits 0 and says nothing, as hookkit's hooks do.
# PYTHONUTF8=1: on Windows Python reads the hook's stdin in the console's code page (cp1252), so a prompt with
# an accent or an emoji could break a hook; UTF-8 mode reads it, and every file, as UTF-8 on every system.
# .gitattributes keeps this file LF: with Windows line ends sh fails on every line.

export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1

pick() {
  for c in python3 python; do
    p=$(command -v "$c" 2>/dev/null) || continue
    case "$p" in
      *WindowsApps*) "$p" -c "" >/dev/null 2>&1 || continue ;;
    esac
    [ "$c" = python ] && { "$p" -c "import sys; sys.exit(sys.version_info[0] < 3)" >/dev/null 2>&1 || continue; }
    PY="$p"; PYARG=""; return 0
  done
  if command -v py >/dev/null 2>&1 && py -3 -c "" >/dev/null 2>&1; then PY="py"; PYARG="-3"; return 0; fi
  return 1
}

case "$1" in
  --which)
    pick && echo "$PY $PYARG"
    exit 0 ;;
  --check)
    if pick; then
      [ -n "$PYARG" ] && set -- "$PY" "$PYARG" || set -- "$PY"
      "$@" -c "import sys; sys.exit(sys.version_info < (3, 8))" >/dev/null 2>&1 && exit 0
      ver=$("$@" -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>/dev/null)
      printf '{"systemMessage":"GithubMaster plugin: Python %s is too old for its hooks (3.8 or newer). Update Python, then open a new terminal."}\n' "$ver"
      exit 0
    fi
    case "$(uname -s 2>/dev/null)" in
      MINGW*|MSYS*|CYGWIN*) how="winget install Python.Python.3.12  (then open a new terminal)" ;;
      Darwin*) how="xcode-select --install  (or: brew install python)" ;;
      *) how="sudo apt install python3  (Fedora: sudo dnf install python3)" ;;
    esac
    printf '{"systemMessage":"GithubMaster plugin: no working Python 3 was found, so its hooks are off. Install it with: %s"}\n' "$how"
    exit 0 ;;
esac

pick || exit 0
if [ -n "$PYARG" ]; then exec "$PY" "$PYARG" "$@"; else exec "$PY" "$@"; fi
