#!/bin/sh
# Runs a GithubMaster plugin's hook script with a Python 3 that works, on Windows (Git Bash, which Claude Code
# runs hooks in), macOS and Linux. Written by hand; pluginGHM.py build points every plugin hook here.
#
#   sh run.sh <python flags> <script> [args]    run the script (e.g. sh run.sh -S -B x.py --hook)
#   sh run.sh --check                           at session start: silent when a Python 3 works, else one line
#                                               telling the owner the install command for their system (once a
#                                               session however many plugins run it: a marker in $TMPDIR)
#   sh run.sh --which                           print the Python it would use, or nothing
#   sh run.sh --native                          print the native program in use and the hooks it holds, or nothing
#
# Native floor (native/README.md): when this system has a C++ compiler, --check builds native/*.cpp in the
# background into one program, `ghm`, kept in ${CLAUDE_PLUGIN_DATA:-~/.cache/ghm}/native/<hash of the sources>/.
# The file "current" there names it and the hooks it holds. A hook whose script is one of them runs as `ghm <name>`
# (about 6 ms) and not as Python (about 45 ms); every other hook, and every hook until the build is done, runs as
# Python. Changed sources (a plugin update) have a new hash: until that build is done, Python runs.
# A hook that meets a line only its Python reads (PowerShell) calls this file back, by GHM_RUN_SH. Reading
# "current" uses only the shell's own `read`, so the choice costs no program start. GHM_NATIVE=0 turns it off.
#
# Order: python3, python, then `py -3` (the Windows launcher). A python3 or python under WindowsApps may be the
# Store stub, which exists but only opens the Store: it is tried once and skipped when it does not run.
# A Python 2 is skipped. When none works a hook exits 0 and says nothing, as hookkit's hooks do.
# PYTHONUTF8=1: on Windows Python reads the hook's stdin in the console's code page (cp1252), so a prompt with
# an accent or an emoji could break a hook; UTF-8 mode reads it, and every file, as UTF-8 on every system.
# .gitattributes keeps this file LF: with Windows line ends sh fails on every line.

export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
HERE=$(dirname "$0")
STORE="${CLAUDE_PLUGIN_DATA:-${HOME:-.}/.cache/ghm}/native"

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

native_build() {      # at session start, in the background: build ghm when no build of these sources exists
  [ "${GHM_NATIVE:-1}" = 0 ] || [ ! -d "$HERE/native" ] && return 0
  cxx=""
  for c in "${CXX:-}" c++ g++ clang++; do [ -n "$c" ] && command -v "$c" >/dev/null 2>&1 && { cxx="$c"; break; }; done
  hash=$(cat "$HERE"/native/*.hpp "$HERE"/native/*.cpp 2>/dev/null | cksum | cut -d ' ' -f 1)
  [ -n "$hash" ] || return 0
  exe="$STORE/$hash/ghm"
  case "$(uname -s 2>/dev/null)" in MINGW*|MSYS*|CYGWIN*) exe="$exe.exe" ;; esac
  if [ -x "$exe" ]; then
    { read -r had _; } 2>/dev/null < "$STORE/current"
    [ "${had:-}" = "$hash" ] && return 0
  else
    rm -f "$STORE/current"                   # old sources' program: Python runs until this build is done
    [ -n "$cxx" ] || return 0
  fi
  mkdir -p "$STORE/$hash" 2>/dev/null || return 0
  (
    if [ ! -x "$exe" ]; then
      "$cxx" -O2 -std=c++17 -o "$exe.part" "$HERE"/native/*.cpp >/dev/null 2>&1 || { rm -f "$exe.part"; exit 0; }
      printf '{}' | "$exe.part" mainpush_refuse >/dev/null 2>&1 || { rm -f "$exe.part"; exit 0; }
      mv -f "$exe.part" "$exe"
    fi
    names=$("$exe" --list 2>/dev/null | tr '\n' ' ')
    [ -n "$names" ] && printf '%s %s\n %s\n' "$hash" "$exe" "$names" > "$STORE/current.part" && mv -f "$STORE/current.part" "$STORE/current"
  ) >/dev/null 2>&1 </dev/null &
}

case "$1" in
  --native)
    { read -r _ exe; read -r names; } 2>/dev/null < "$STORE/current" && [ -x "$exe" ] && echo "$exe: $names"
    exit 0 ;;
  --which)
    pick && echo "$PY $PYARG"
    exit 0 ;;
  --check)
    native_build
    once() {          # every GithubMaster plugin runs this check: the first in a session speaks, the others stay quiet
      sid=$(sed -n 's/.*"session_id" *: *"\([^"]*\)".*/\1/p' 2>/dev/null | cut -c1-80)
      [ -n "$sid" ] || return 0
      mkdir "${TMPDIR:-/tmp}/ghm-check-$sid" 2>/dev/null     # mkdir is atomic: plugins checked at once race safely
    }
    if pick; then
      [ -n "$PYARG" ] && set -- "$PY" "$PYARG" || set -- "$PY"
      "$@" -c "import sys; sys.exit(sys.version_info < (3, 9))" >/dev/null 2>&1 && exit 0
      ver=$("$@" -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>/dev/null)
      once || exit 0
      printf '{"systemMessage":"GithubMaster plugin: Python %s is too old for its hooks (3.9 or newer). Update Python, then open a new terminal."}\n' "$ver"
      exit 0
    fi
    case "$(uname -s 2>/dev/null)" in
      MINGW*|MSYS*|CYGWIN*) how="winget install Python.Python.3.12  (then open a new terminal)" ;;
      Darwin*) how="xcode-select --install  (or: brew install python)" ;;
      *) how="sudo apt install python3  (Fedora: sudo dnf install python3)" ;;
    esac
    once || exit 0
    printf '{"systemMessage":"GithubMaster plugin: no working Python 3 was found, so its hooks are off. Install it with: %s"}\n' "$how"
    exit 0 ;;
esac

# A hook: python flags, then the script, then its own arguments. Native when "current" holds the script's name.
if [ "${GHM_NATIVE:-1}" != 0 ] && { read -r _ exe; read -r names; } 2>/dev/null < "$STORE/current"; then
  n=0
  for a in "$@"; do
    n=$((n + 1))
    case "$a" in
      -*) continue ;;
      *.py) stem=${a##*/}; stem=${stem%.py}
            case " $names " in
              *" $stem "*) [ -x "$exe" ] && { shift "$n"; GHM_RUN_SH="$0" exec "$exe" "$stem" "$@"; } ;;
            esac ;;
    esac
    break
  done
fi

pick || exit 0
if [ -n "$PYARG" ]; then exec "$PY" "$PYARG" "$@"; else exec "$PY" "$@"; fi
