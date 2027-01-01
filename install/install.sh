#!/bin/sh
# GithubMaster's one-line installer for macOS, Linux and cloud containers (Claude Code on the web, Codespaces).
#
#   curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.sh | sh
#
# What it does, in order. Each step is skipped when what it makes is already there, so running it again is safe
# and is also how GithubMaster is repaired.
#   1. git            needed by every piece; installed with the system's package manager when missing
#   2. uv             the Python installer that does the rest (https://astral.sh/uv)
#   3. python         every hook runs `python`; when that is not a python 3.11 or newer, uv installs 3.12 as `python`
#   4. ghm            the GithubMaster command, as a uv tool (`uv tool install`), on PATH
#   5. ghm setup      GithubMaster kept in ~/.githubmaster/home, where hooks can find it across updates
#
# Settings, as environment variables before `sh`:
#   GHM_SOURCE=<pip source>   what to install (default: this repository's main branch). A folder works too.
#   GHM_TOOLS=1               also install every program the pieces run (rtk, graphify, claude...)
# Nothing here needs a password, except the package manager for git when git is missing and you are not root.

set -eu

SOURCE="${GHM_SOURCE:-git+https://github.com/max0wellseltzer-wow/GithubMaster}"
BIN="${HOME}/.local/bin"

say() { printf '\033[1m==> %s\033[0m\n' "$*"; }
fail() { printf '\033[1;31mGithubMaster install stopped: %s\033[0m\n' "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }
as_root() { if [ "$(id -u)" = 0 ]; then "$@"; elif have sudo; then sudo "$@"; else fail "need root to run: $*"; fi; }

CALLER_PATH="${PATH}"   # the PATH a new terminal starts with: update-shell must look at this one, not ours
case ":${PATH}:" in *":${BIN}:"*) ;; *) PATH="${BIN}:${PATH}"; export PATH ;; esac

say "1/5 git"
if ! have git; then
  if [ "$(uname -s)" = Darwin ]; then
    xcode-select --install 2>/dev/null || true
    fail "macOS is installing its command line tools (a window opened). When it finishes, run this again."
  elif have apt-get; then as_root apt-get update -y && as_root apt-get install -y git
  elif have dnf; then as_root dnf install -y git
  elif have pacman; then as_root pacman -S --noconfirm git
  elif have zypper; then as_root zypper install -y git
  elif have apk; then as_root apk add git
  else fail "git is missing and no package manager was found. Install git, then run this again."
  fi
fi

say "2/5 uv"
if ! have uv; then
  have curl || fail "curl is missing. Install curl, then run this again."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  have uv || fail "uv was installed but is not on PATH. Open a new terminal and run this again."
fi

say "3/5 python"
python_ok() { have python && python -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; }
if ! python_ok; then
  uv python install 3.12 --default
  python_ok || fail "uv installed python 3.12, but \`python\` is still not it. Put ${BIN} first on PATH and run this again."
fi

say "4/5 ghm"
uv tool install --force --python "$(command -v python)" "$SOURCE"
UV="$(command -v uv)"
# uv exits non-zero when the folder is not on PATH and it cannot tell which shell's start-up file to write. That was
# hidden, and the last lines still said only "open a new terminal" (2026-12-26). Now the last lines say the step left.
# uv exits non-zero too when the start-up files already hold the line (this script run again in the same terminal):
# nothing is left then, and only uv's own words tell the two apart.
ON_PATH=1
SAID="$(PATH="${CALLER_PATH}" "$UV" tool update-shell 2>&1)" || case "$SAID" in *"already up-to-date"*) ;; *) ON_PATH=0 ;; esac
have ghm || fail "ghm was installed but is not on PATH. Open a new terminal and run this again."

say "5/5 ghm setup"
ghm setup --source "$SOURCE" --force
if [ "${GHM_TOOLS:-0}" = 1 ]; then
  say "the programs the pieces run"
  ghm ready --all --install-tools || true
fi

printf '\n\033[1;32mGithubMaster is installed.\033[0m Open a NEW terminal, then:\n'
printf '  ghm init        set up a folder, step by step\n'
printf '  ghm help        every command\n'
if [ "$ON_PATH" = 0 ]; then
  printf '\n\033[1mOne step is left to you:\033[0m uv could not put %s on your PATH. If the new terminal says\n' "${BIN}"
  printf '"ghm: command not found", add this line to your shell start-up file (~/.profile, ~/.bashrc or ~/.zshrc),\n'
  printf 'then open another terminal:\n  export PATH="%s:$PATH"\n' "${BIN}"
fi
