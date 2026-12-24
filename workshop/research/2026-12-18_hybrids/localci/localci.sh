#!/bin/bash
# localci: run the Linux half of each repo's CI by hand, when GitHub starts no hosted job.
#
# Why: on 2026-12-18 every hosted job on the account ended with zero steps ("recent account payments have failed
# or your spending limit needs to be increased"). The steps below are copied from each repo's workflow file, so a
# session can still say "this is what CI would have printed" for Linux. Windows and macOS are NOT covered.
#
#   bash localci.sh forge ghm            the two fast sets
#   bash localci.sh ghm-extra            GithubMaster's native, install and apps jobs
#   bash localci.sh ember deck           the repos' own test commands (they have no hosted job)
#   PYS="3.12" bash localci.sh forge     one Python only (default: 3.11 3.12 3.13)
#
# Needs: uv (it fetches each Python), and for ghm-extra a C++ compiler, node 22 and cargo.
# REPOS  the folder that holds the checkouts (default: the folder above this GithubMaster checkout).
# OUT    where logs and results.tsv go (default: a new folder under ${TMPDIR:-/tmp}).
# Each row of results.tsv: repo, python or job, step, exit code and the step's last line. Exit 1 if any row failed.
# ghm-extra installs into a scratch HOME under OUT, never the real one. It takes minutes (it compiles rtk).
# One heavy job at a time: these sets load every CPU, and a timed measurement run beside them can be pushed
# over its own time limit.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
REPOS=${REPOS:-$(cd "$HERE/../../../../.." && pwd)}
OUT=${OUT:-$(mktemp -d "${TMPDIR:-/tmp}/localci-XXXXXX")}
PYS=${PYS:-"3.11 3.12 3.13"}
mkdir -p "$OUT"
RES="$OUT/results.tsv"
bad=0

# step REPO COLUMN NAME command...   runs it in the current folder, logs it, writes one row
step() {
  local repo=$1 col=$2 name=$3; shift 3
  local log="$OUT/$repo-$col-$(echo "$name" | tr -c 'A-Za-z0-9' '_').log"
  ( "$@" ) > "$log" 2>&1     # its own shell: a set's set -e, cd and exports end with it
  local rc=$?
  [ $rc -ne 0 ] && bad=1
  printf '%s\t%s\t%s\t%s\t%s\n' "$repo" "$col" "$name" "$rc" "$(tail -n 1 "$log" | cut -c1-100)" | tee -a "$RES"
}
py() { local v=$1; shift; uv run -q --no-project --python "$v" "$@"; }

forge() {   # forge/.github/workflows/test.yml
  cd "$REPOS/forge" || return
  for v in $PYS; do
    step forge "$v" "unittest discover" py "$v" python -m unittest discover -s tests -q
    step forge "$v" "catalog --check" py "$v" python -m forge catalog --check
  done
}

ghm() {     # GithubMaster/.github/workflows/ci.yml, job checks
  cd "$REPOS/GithubMaster" || return
  for v in $PYS; do
    step GithubMaster "$v" "selftests" py "$v" --with pytest python -B workshop/bench/benchGHM.py --selftests
    step GithubMaster "$v" "selftests --crlf" py "$v" --with pytest python -B workshop/bench/benchGHM.py --selftests --crlf
    step GithubMaster "$v" "dupes --all" py "$v" python -S -B loadout/checks/dupes/dupes.clones/dupes_check.py --all
    step GithubMaster "$v" "checkup" py "$v" python -B workshop/bench/checkupGHM.py
    step GithubMaster "$v" "surface" py "$v" python -B workshop/bench/surfaceGHM.py
  done
}

ghm_native_run() {
  export CLAUDE_PLUGIN_DATA="$OUT/plugin-data"
  sh loadout/plugins/run.sh --check
  for _ in $(seq 1 120); do [ -f "$CLAUDE_PLUGIN_DATA/native/current" ] && break; sleep 1; done
  sh loadout/plugins/run.sh --native | grep mainpush_refuse &&
    echo '{"tool_name":"Bash","tool_input":{"command":"git push origin main"}}' |
      sh loadout/plugins/run.sh -S -B loadout/guards/mainpush/mainpush.refuse/mainpush_refuse.py | grep -q deny
}
ghm_install() {
  set -e
  export HOME="$OUT/home"; mkdir -p "$HOME"
  git config --global user.name ci; git config --global user.email ci@example.invalid
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"; unset GHM_HOME
  uv build --out-dir "$OUT/dist"
  GHM_SOURCE="$(ls "$OUT"/dist/*.whl)" sh install/install.sh
  cd "$OUT"
  ghm version; ghm where
  mkdir -p "$OUT/ws" && git -C "$OUT/ws" init -q
  ghm init "$OUT/ws" --kind existing --stack lean --install-tools --yes
  ghm api status "$OUT/ws"; ghm doctor "$OUT/ws"
  ghm uninstall "$OUT/ws" --yes
  test ! -f "$OUT/ws/config/stack.txt"
  ghm new seed "$OUT/seeded" --purpose "a CI check that a start works here"
  ghm list
}
ghm_vscode() { set -e; cd apps/vscode; npm ci; npm test; npx vsce package --no-dependencies --skip-license --out "$OUT/ext.vsix"; }
ghm_ui() { local f; for f in $(git ls-files 'apps/ui/*.js'); do node --check "$f" || return 1; done; }

ghm_extra() {   # ci.yml, jobs native, install, apps (hosted CI skips all three on a draft pull request)
  cd "$REPOS/GithubMaster" || return
  step GithubMaster native "build, every warning on" c++ -O2 -std=c++17 -Wall -Wextra -Werror -o "$OUT/ghm" loadout/plugins/native/*.cpp
  step GithubMaster native "parity" py 3.12 python -B loadout/plugins/native/parity.py --exe "$OUT/ghm"
  step GithubMaster native "run.sh builds and routes" ghm_native_run
  step GithubMaster install "build, install, init, doctor, uninstall, new" ghm_install
  step GithubMaster apps "vscode: npm ci, test, package" ghm_vscode
  step GithubMaster apps "dashboard scripts parse" ghm_ui
}

ember() {   # ember has no workflow; its CLAUDE.md names this command
  cd "$REPOS/ember" || return
  for v in $PYS; do
    step ember "$v" "unittest discover" py "$v" python -B -m unittest discover -s tests -q
    step ember "$v" "selftest" py "$v" python -B -m ember selftest
  done
}

deck() {    # deck/.github/workflows/tests.yml runs on Max's PC; this is the same suite on Linux
  cd "$REPOS/deck" || return
  for v in $PYS; do
    step deck "$v" "unittest discover" env DECK_LIVE_URL=tests.test_deck.NO_LINK uv run -q --no-project --python "$v" python -B -m unittest discover -s tests
  done
}

[ $# -eq 0 ] && { sed -n '2,19p' "$0"; exit 2; }
for set in "$@"; do
  case "$set" in
    forge) forge ;; ghm) ghm ;; ghm-extra) ghm_extra ;; ember) ember ;; deck) deck ;;
    *) echo "unknown set: $set (forge, ghm, ghm-extra, ember, deck)"; exit 2 ;;
  esac
done
echo "results: $RES"
exit $bad
