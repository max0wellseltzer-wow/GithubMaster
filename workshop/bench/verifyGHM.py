"""verifyGHM: changed GithubMaster? One command for the eight proofs a change must pass, run side by side.

    gate     config/checks.txt, as the pre-commit hook runs it (check_gate.py --run)
    checkup  workshop/bench/checkupGHM.py: GithubMaster's own parts and whole, `0 faults`
    surface  workshop/bench/surfaceGHM.py: every `ghm` command still prints what CONTRACT.md promises
    noargs   workshop/bench/noargsGHM.py: every *GHM.py and install.py run bare says how to use it, no traceback
    speed    workshop/bench/speedGHM.py: no selftest (timed by the gate's run) and no hook far past its budget in
             workshop/bench/speed/budget.json, the machine's speed calibrated under the same load
    start    benchGHM.py --startgate --budgeted: each preset with a `start_bytes` budget stays within it (hooks,
             skill and agent descriptions, rules, CLAUDE.md), and its start hooks print the same bytes at every start
    blocks   workshop/bench/blocksGHM.py check: no installed hook reads a file no piece writes when a close name is
             written (a wire cut by a rename or a typo)
    strain   workshop/bench/strainGHM.py: no piece this branch changed is asleep (a tool's old name) or breaks on a huge
             input. Run last and alone: it times hooks

    python -B workshop/bench/verifyGHM.py           one line per proof, then VERIFY OK or VERIFY FAILED: <names>
    python -B workshop/bench/verifyGHM.py --json    the same as one JSON object: {"ok", "proofs": [{"name", "ok",
                                                    "exit", "last", "next", "tail"}]}
    python -B workshop/bench/verifyGHM.py --full    the eight, then what GitHub Actions' ci.yml used to run besides,
                                                    one after another (minutes more): see FULL below

GitHub Actions runs nothing on this account (2026-12-31, Max: "We can not rely on github actions"), so this is the proof
a change gets. VERIFY OK records the tree of the files it proved in the clone's .git/info/ghm-proved.txt
(hookkit.prove): .githooks/pre-push lets a branch go only when its tip holds exactly a proved tree, and ship.py look
and the merge queue read the same record where GitHub shows no check. Files changed while it ran: nothing recorded.

FULL, each skipped (named, not failed) on a machine without its program; run it before a release and on Max's
Windows PC, which is the only Windows proof there is now:
    crlf       benchGHM.py --selftests --crlf: the selftests again with Windows newlines
    workbench  apps/workbench/workbench.py --selftest
    plugin     apps/free-plugin/pack.py --selftest (needs openpyxl and pillow)
    native     loadout/plugins/native built with every warning on, then parity.py (Linux: and --fuzz 20 --seed 1)
    vscode     apps/vscode: npm ci, npm test, vsce package; every apps/ui/*.js parses (node --check)
    desktop    apps/desktop/src-tauri: cargo test (Linux needs the webkit2gtk libraries; apps/desktop/README.md)
    install    the package built (uv build), installed by install/install.sh (Windows: install.ps1) into a throwaway
               home, and `ghm` sets up a workspace there, checks it and takes itself out

It runs at a lower CPU priority (nice 10; GHM_VERIFY_NICE=0 for none), so a commit's gate beside it is served first.
Each proof that failed gets the tail of its output and a `next:` line, what to do about it. Exit 0 all held, 1 not.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "loadout" / "kits"))
import hookkit  # noqa: E402
PROOFS = (
    ("gate", [sys.executable, "-S", "-B", "loadout/checks/gate/gate.base/check_gate.py", "--run"]),
    ("checkup", [sys.executable, "-B", "workshop/bench/checkupGHM.py"]),
    ("surface", [sys.executable, "-B", "workshop/bench/surfaceGHM.py"]),
    ("noargs", [sys.executable, "-B", "workshop/bench/noargsGHM.py"]),
    ("speed", [sys.executable, "-B", "workshop/bench/speedGHM.py", "check"]),   # main() adds --since and --done
    ("start", [sys.executable, "-B", "workshop/bench/benchGHM.py", "--startgate", "--budgeted"]),
    ("blocks", [sys.executable, "-B", "workshop/bench/blocksGHM.py", "check"]),
    ("strain", [sys.executable, "-B", "workshop/bench/strainGHM.py"]),      # last: main() runs it after the others
)
TAIL = 15   # lines of a failed proof's output shown
NEXT = {    # what to do when a proof fails
    "gate": "each `FAILED` line above names a config/checks.txt command: run that one alone, fix what it says "
            "(a selftest: provenGHM.py --quick checks each fix in seconds)",
    "checkup": "each fault line names the file and what is untrue there: fix that file (or the page that says it)",
    "surface": "a ghm command prints something new: on purpose, run surfaceGHM.py update <case> and fix CONTRACT.md; "
               "else fix the code",
    "noargs": "each line names a script that tracebacks, hangs or is silent with no arguments: print its usage lines "
              "and a next step, exit 2",
    "speed": "each SLOW line names a selftest or hook far past its budget: profile it (.claude/skills/profile-first) and "
             "make it fast again; slower on purpose, run speedGHM.py update and say why in the commit",
    "start": "a preset is over its start_bytes, or a start hook prints new bytes at every start: cut what the named "
             "hook or description says, or move a counter or clock out of start text; raise a budget only on purpose",
    "blocks": "each `unfed` or `loose` line names a file one piece reads and nothing writes: put the piece that writes it in "
              "that stack, or mend the name",
    "strain": "EMPTY: make the installer bring its file; ASLEEP: name the tool as Claude Code does today, beside the old name; BREAKS: feed the named hook that shape "
              "(strainGHM.py <piece>) and make it answer within ten seconds",
}
WINDOWS = os.name == "nt"
INSTALL_SH = """set -e
home="$1"; export HOME="$home" PATH="$home/.local/bin:$PATH"; unset GHM_HOME
uv build -q --out-dir "$home/dist"
GHM_SOURCE="$(ls "$home"/dist/*.whl)" sh install/install.sh
ws="$home/ws"; mkdir -p "$ws"; git -C "$ws" init -q
ghm version; ghm where
ghm init "$ws" --kind existing --stack lean --yes
ghm api status "$ws"; ghm doctor "$ws"; ghm uninstall "$ws" --yes
test ! -f "$ws/config/stack.txt"
ghm new seed "$home/seeded" --purpose "a local check that a start works here"; ghm list
"""
INSTALL_PS1 = """$ErrorActionPreference = 'Stop'; $h = $args[0]; $env:HOME = $h; $env:USERPROFILE = $h
Remove-Item Env:GHM_HOME -ErrorAction SilentlyContinue; $env:PATH = "$h\\.local\\bin;$env:PATH"
uv build -q --out-dir "$h\\dist"; if ($LASTEXITCODE) { exit 1 }
$env:GHM_SOURCE = (Get-ChildItem "$h\\dist\\*.whl").FullName; ./install/install.ps1
$ws = "$h\\ws"; New-Item -ItemType Directory $ws | Out-Null; git -C $ws init -q
foreach ($a in @(@('version'), @('where'), @('init', $ws, '--kind', 'existing', '--stack', 'lean', '--yes'),
                 @('api', 'status', $ws), @('doctor', $ws), @('uninstall', $ws, '--yes'), @('list'))) {
  & ghm @a; if ($LASTEXITCODE) { exit 1 } }
if (Test-Path "$ws\\config\\stack.txt") { exit 1 }
"""
# The jobs of the retired .github/workflows/ci.yml that the eight above do not run: (name, programs or modules it
# needs, steps(tmp) -> [(folder under ROOT, argv)], run one after another)
FULL = (
    ("crlf", (), lambda tmp: [(".", [sys.executable, "-B", "workshop/bench/benchGHM.py", "--selftests", "--crlf"])]),
    ("workbench", (), lambda tmp: [(".", [sys.executable, "-B", "apps/workbench/workbench.py", "--selftest"])]),
    ("plugin", ("openpyxl", "PIL"), lambda tmp: [(".", [sys.executable, "-B", "apps/free-plugin/pack.py", "--selftest"])]),
    ("native", ("g++" if WINDOWS else "c++",), lambda tmp: [
        (".", ["g++" if WINDOWS else "c++", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", *(["-static"] * WINDOWS),
               "-o", str(Path(tmp) / ("ghm.exe" if WINDOWS else "ghm")),
               *sorted(str(p) for p in (ROOT / "loadout/plugins/native").glob("*.cpp"))]),
        (".", [sys.executable, "-B", "loadout/plugins/native/parity.py", "--exe", str(Path(tmp) / ("ghm.exe" if WINDOWS else "ghm"))]),
        *([(".", [sys.executable, "-B", "loadout/plugins/native/parity.py", "--exe", str(Path(tmp) / "ghm"), "--fuzz", "20",
                  "--seed", "1"])] if sys.platform.startswith("linux") else [])]),
    ("vscode", ("npm", "npx", "node"), lambda tmp: [
        ("apps/vscode", [shutil.which("npm") or "npm", "ci", "--no-audit", "--no-fund"]),
        ("apps/vscode", [shutil.which("npm") or "npm", "test"]),
        ("apps/vscode", [shutil.which("npx") or "npx", "vsce", "package", "--no-dependencies", "--skip-license", "--out",
                         str(Path(tmp) / "githubmaster.vsix")]),
        *((".", ["node", "--check", f]) for f in subprocess.run(["git", "ls-files", "apps/ui/*.js"], cwd=ROOT,
                                                               capture_output=True, text=True).stdout.split())]),
    ("desktop", ("cargo",), lambda tmp: [("apps/desktop/src-tauri", ["cargo", "test", "-q"])]),
    ("install", ("uv", "pwsh") if WINDOWS else ("uv", "sh"), lambda tmp: [
        (".", ["pwsh", "-NoProfile", "-Command", INSTALL_PS1, tmp] if WINDOWS else ["sh", "-c", INSTALL_SH, "install", tmp])]),
)


def missing(needs: tuple) -> list:
    """The programs (on PATH) or Python modules a FULL proof needs that this machine lacks."""
    import importlib.util
    return [n for n in needs if not shutil.which(n) and not (n.isidentifier() and importlib.util.find_spec(n))]


def full_proof(name: str, steps) -> tuple:
    """One FULL proof: (exit, output lines). The first step that fails ends it."""
    out: list = []
    with tempfile.TemporaryDirectory(prefix=f"verify-{name}-") as tmp:
        for folder, argv in steps(tmp):
            code, lines = run(argv, ROOT / folder)
            out += [f"$ {' '.join(argv[:6])}{' ...' if len(argv) > 6 else ''}"] + lines[-40:]
            if code:
                return code, out
    return 0, out or ["(nothing to run)"]


def run(command: list[str], cwd: Path = ROOT) -> tuple[int, list[str]]:
    # the gate's checks side by side: GithubMaster's own share nothing (the bench's selftests each use their own temp folders)
    env = {**os.environ, "GHM_GATE_JOBS": os.environ.get("GHM_GATE_JOBS") or "8"}
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return done.returncode, (done.stdout + done.stderr).strip().splitlines() or ["(no output)"]


def selftest() -> int:
    """Cheap: the FULL table's shape, missing() and full_proof()'s stop at the first failing step. Never runs a proof
    (the bench runs this file's --selftest inside the gate, which verify itself runs)."""
    bad = [f"FULL name {n!r} twice or shared with a proof" for n in {f[0] for f in FULL}
           if [f[0] for f in FULL].count(n) > 1 or n in dict(PROOFS)]
    bad += ["missing() did not name an absent program"] * (missing(("no-such-program-ghm",)) != ["no-such-program-ghm"])
    bad += ["missing() named a module that is here"] * bool(missing(("json",)))
    ok = full_proof("t", lambda tmp: [(".", [sys.executable, "-c", "print('one')"])])
    stop = full_proof("t", lambda tmp: [(".", [sys.executable, "-c", "raise SystemExit(3)"]),
                                        (".", [sys.executable, "-c", "print('never')"])])
    bad += [f"full_proof gave {ok}"] * (ok[0] != 0 or "one" not in ok[1])
    bad += [f"full_proof went on after a failed step: {stop}"] * (stop[0] != 3 or any("never" in x for x in stop[1]))
    for line in bad:
        print("  " + line)
    print("VERIFYGHM SELFTEST " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


def main() -> int:
    if sys.argv[1:2] == ["--selftest"]:
        return selftest()
    # speed reads the selftest times the gate's `benchGHM --selftests` writes during this run, and stops waiting for
    # them once the gate is done (a gate that never ran them leaves speed a note, not a hang)
    since = time.time() - 1
    tree = hookkit.work_tree(ROOT)             # the files this run proves: recorded at the end only if still these
    # yield the CPU, never skip: a commit's gate that a session waits on runs at full priority beside a verify (the two
    # slowed each other into a timeout on 2026-12-18); every proof still runs whole. GHM_VERIFY_NICE=0 turns it off
    if hasattr(os, "nice"):                             # no os.nice on Windows
        try:
            os.nice(int(os.environ.get("GHM_VERIFY_NICE") or "10"))
        except (OSError, ValueError):
            pass
    with tempfile.TemporaryDirectory(prefix="verify-") as tmp:
        done = Path(tmp) / "gate-done"

        def one(proof):
            name, command = proof
            if name == "speed":
                command = command + ["--since", str(since), "--done", str(done)]
            try:
                return run(command)
            finally:
                if name == "gate":
                    done.touch()
        with ThreadPoolExecutor(len(PROOFS)) as pool:
            results = list(pool.map(one, PROOFS[:-1]))
        results.append(run(PROOFS[-1][1]))
    proofs = [{"name": name, "ok": code == 0, "exit": code, "last": lines[-1],
               "next": "" if code == 0 else NEXT[name], "tail": [] if code == 0 else lines[-TAIL:]}
              for (name, _), (code, lines) in zip(PROOFS, results)]
    skipped = []
    for name, needs, steps in FULL if "--full" in sys.argv else ():
        lack = missing(needs)
        if lack:
            skipped.append(f"{name} (no {', '.join(lack)})")
            continue
        code, lines = full_proof(name, steps)
        proofs.append({"name": name, "ok": code == 0, "exit": code, "last": lines[-1],
                       "next": "" if code == 0 else f"the step above it failed: run it alone ({name} in FULL)",
                       "tail": [] if code == 0 else lines[-TAIL:]})
    failed = [proof["name"] for proof in proofs if not proof["ok"]]
    recorded = ""
    if not failed and tree and hookkit.work_tree(ROOT) == tree:
        recorded = hookkit.prove(ROOT, "verifyGHM" + " --full" * ("--full" in sys.argv))
    if "--json" in sys.argv:
        print(json.dumps({"ok": not failed, "proofs": proofs, "skipped": skipped, "recorded": recorded}, indent=1))
        return 1 if failed else 0
    for proof in proofs:
        print(f"{'ok  ' if proof['ok'] else 'FAIL'}  {proof['name']:8} {proof['last']}")
    for proof in proofs:
        if not proof["ok"]:
            print(f"\n--- {proof['name']} (exit {proof['exit']}), last {len(proof['tail'])} lines:")
            print("\n".join(proof["tail"]))
            print(f"next: {proof['next']}")
    if skipped:
        print(f"skip  {len(skipped)} full proof(s) this machine cannot run: {'; '.join(skipped)}")
    if not failed:
        print(f"proof recorded for tree {recorded[:12]} (pre-push reads it)" if recorded else
              "proof NOT recorded: the files changed while it ran (or git could not say); run it again before a push")
    print(f"\nVERIFY FAILED: {', '.join(failed)}" if failed else f"VERIFY OK ({len(proofs)} proofs)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
