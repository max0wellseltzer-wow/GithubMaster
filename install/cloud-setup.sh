#!/bin/sh
# GithubMaster in a cloud environment's setup script (Claude Code on the web), so every cloud session starts with it.
#
# Paste the three lines below into the environment's setup script box (claude.ai/code: the environment menu in the
# session's title bar, then Edit, then Setup script). Change PRESET if you want one; leave it empty for none.
#
#   PRESET=""
#   curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/cloud-setup.sh \
#     | GHM_PRESET="$PRESET" sh
#
# The setup script runs as root in a fresh container, after the session's repositories are cloned, in the folder
# that holds them, before Claude starts. It cannot read the environment's saved variables or secrets: settings go
# on the line itself, as above.
#
# What it does:
#   1. installs ghm with install/install.sh (git, uv, python, ghm, ghm setup); a step already done is skipped
#   2. for each repository here that GithubMaster set up (config/stack.txt or .claude/preset.txt): tracks it and
#      installs the programs its pieces run (rtk, graphify...)
#   3. a repository with .claude/preset.txt gets that preset again with --local, and GHM_PRESET (when given) is put
#      on every repository the same way: only into files git never sees (.claude/settings.local.json and the
#      clone's own exclude file), so nothing shows as changed and nothing can be committed by mistake
#   4. a GithubMaster clone (known by its origin, not its files: no other repository's code is run here) gets its
#      warm hook client built (loadout/hookd: hookc from hookc.c, when cc is there;
#      without it the hooks use hookc.py)
# A failing step is said and skipped: a setup script that fails stops the whole session from starting.

set -u
if [ "${1:-}" = "--shim" ]; then SHIM_ONLY="${2:-GithubMaster}"; fi
SOURCE="${GHM_SOURCE:-git+https://github.com/max0wellseltzer-wow/GithubMaster}"
INSTALLER="${GHM_INSTALLER:-https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.sh}"
export PATH="${HOME}/.local/bin:${PATH}"
ghm_shim() {
  py="$(command -v python3 || command -v python)" || return 1
  mkdir -p "${HOME}/.local/bin" && clone="$(cd "$1" && pwd)" || return 1
  printf '#!/bin/sh\nexec "%s" -B "%s/loadout/ghmGHM.py" "$@"\n' "$py" "$clone" > "${HOME}/.local/bin/ghm"
  chmod +x "${HOME}/.local/bin/ghm" && echo "GithubMaster: ghm on PATH as a shim to ${clone}"
}
if [ -n "${SHIM_ONLY:-}" ]; then ghm_shim "${SHIM_ONLY}"; exit $?; fi
# This script runs as root, before Claude and beside every repository of the session: only a clone of the GithubMaster
# it installs from (its origin ends in the same owner/name) may give it code to run. Having loadout/ is not enough.
wanted="$(printf '%s' "$SOURCE" | sed -e 's#^git+##' -e 's#@[^/@:]*$##' -e 's#/$##' -e 's#\.git$##' -e 's#^.*[/:]\([^/:]*/[^/:]*\)$#\1#' | tr '[:upper:]' '[:lower:]')"
ghm_clone() {
  [ -f "$1/.git/config" ] || return 1
  url="$(git config --file "$1/.git/config" --get remote.origin.url 2>/dev/null | sed -e 's#/$##' -e 's#\.git$##' | tr '[:upper:]' '[:lower:]')"
  case "$url" in */"$wanted"|*:"$wanted") return 0 ;; esac
  return 1
}

if [ -f "${INSTALLER}" ]; then GHM_SOURCE="$SOURCE" sh "${INSTALLER}" || echo "GithubMaster: install failed (above); sessions start without it"
else
  # Downloaded first, then run. In `curl | sh` the `||` saw only sh, and sh exits 0 on the nothing a failed download
  # leaves: a failed download was never said (2026-12-26). </dev/null: this script itself is often read from a pipe,
  # and a step of the installer that reads its input would eat the lines below.
  tmp="$(mktemp)" && curl -fsSL "${INSTALLER}" -o "$tmp" && GHM_SOURCE="$SOURCE" sh "$tmp" </dev/null \
    || echo "GithubMaster: install failed (above); sessions start without it"
  [ -n "${tmp:-}" ] && rm -f "$tmp"
fi
# No ghm after the install (no network, a failed uv step): a shim to a GithubMaster clone here, so `ghm` is never
# "command not found" in a cloud session. `sh cloud-setup.sh --shim <clone>` writes only the shim (cloudGHM.py can call it).
command -v ghm >/dev/null 2>&1 || for repo in */; do
  [ -f "${repo}loadout/ghmGHM.py" ] && ghm_clone "${repo%/}" && { ghm_shim "${repo%/}"; break; }
done
command -v ghm >/dev/null 2>&1 || exit 0

for repo in */; do
  repo="${repo%/}"
  [ -d "${repo}/.git" ] || continue
  [ -f "${repo}/loadout/hookd/hookd.py" ] && ghm_clone "${repo}" && { python -B "${repo}/loadout/hookd/hookd.py" build || true; }
  preset=""
  [ -f "${repo}/.claude/preset.txt" ] && preset="$(head -n 1 "${repo}/.claude/preset.txt" | cut -d' ' -f1)"
  [ -n "${GHM_PRESET:-}" ] && preset="${GHM_PRESET}"
  if [ -f "${repo}/config/stack.txt" ] || [ -n "${preset}" ]; then
    echo "GithubMaster: ${repo}"
    ghm track "${repo}" || true
    [ -n "${preset}" ] && { ghm preset apply "${preset}" "${repo}" --local || echo "GithubMaster: preset ${preset} not applied to ${repo}"; }
    ghm ready "${repo}" --install-tools || true
  fi
done
exit 0
