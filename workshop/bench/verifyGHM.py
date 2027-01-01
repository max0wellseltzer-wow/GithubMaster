"""verifyGHM: changed GithubMaster? One command for the seven proofs a change must pass, run side by side.

    gate     config/checks.txt, as the pre-commit hook runs it (check_gate.py --run)
    checkup  workshop/bench/checkupGHM.py: GithubMaster's own parts and whole, `0 faults`
    surface  workshop/bench/surfaceGHM.py: every `ghm` command still prints what CONTRACT.md promises
    noargs   workshop/bench/noargsGHM.py: every *GHM.py and install.py run bare says how to use it, no traceback
    start    benchGHM.py --startgate --budgeted: each preset with a `start_bytes` on record is measured (hooks,
             skill and agent descriptions, rules, CLAUDE.md; growth is shown, no limit), and its start hooks print the
             same bytes at every start;
             its last line counts the presets measured and the ones it could not apply
    blocks   workshop/bench/blocksGHM.py check: no installed hook reads a file no piece writes when a close name is
             written (a wire cut by a rename or a typo)
    recycled smallestGHM.py --recycled: the 194 harmful calls that ranked 828 versions of GHM are still stopped and the
             90 ordinary ones still pass, but for the rows marked `known` in recycled.jsonl
    strain   workshop/bench/strainGHM.py: no piece this branch changed is asleep (a tool's old name) or breaks on a huge
             input. Run last and alone: it times hooks

    python -B workshop/bench/verifyGHM.py           one line per proof, then VERIFY OK or VERIFY FAILED: <names>
    python -B workshop/bench/verifyGHM.py --json    the same as one JSON object: {"ok", "proofs": [{"name", "ok",
                                                    "exit", "last", "next", "tail"}], "informs": [{"name", "lines", "next"}]}
    python -B workshop/bench/verifyGHM.py --full    the seven, then what GitHub Actions ran besides (ci.yml, toy.yml),
                                                    one after another (minutes more): see FULL below
    python -B workshop/bench/verifyGHM.py --selftest

GitHub Actions runs nothing on this account (2026-12-31, Max: "We can not rely on github actions"), so this is the proof
a change gets. VERIFY OK records the tree of the files it proved in the clone's .git/info/ghm-proved.txt
(hookkit.prove): .githooks/pre-push lets a branch go only when its tip holds exactly a proved tree, and ship.py look
and the merge queue read the same record where GitHub shows no check. Files changed while it ran: nothing recorded.
A --full run that skipped a job records it as `verifyGHM --full skipped=<names>`, so a release can see what was not run;
one that skipped every FULL job records plain `verifyGHM`.

FULL, each skipped (named, not failed) on a machine without its program; run it before a release and on Max's
Windows PC, which is the only Windows proof there is now:
    crlf       benchGHM.py --selftests --crlf: the selftests again with Windows newlines
    workbench  apps/workbench/workbench.py --selftest
    plugin     apps/free-plugin/pack.py --selftest (needs openpyxl and pillow: pip install openpyxl pillow)
    native     loadout/plugins/native built with every warning on, then parity.py (Linux: and --fuzz 20 --seed 1)
    vscode     apps/vscode: npm ci, npm test, vsce package; every apps/ui/*.js parses (node --check)
    desktop    apps/desktop/src-tauri: cargo test (Linux needs the webkit2gtk libraries; apps/desktop/README.md)
    install    the piece map made (benchGHM --map, as the package carries it), the package built (uv build), installed
               by install/install.sh (Windows: install.ps1, in pwsh or Windows PowerShell) into a throwaway home, and
               `ghm` sets up a workspace there, checks it, takes itself out and makes a seed. HOME, USERPROFILE,
               APPDATA, LOCALAPPDATA and uv's tool folders all point into that home, so the real ghm is not touched.
               `--install-tools` (ci.yml ran it) only with GHM_VERIFY_INSTALL_TOOLS=1: it installs real programs
               (winget, npm -g) outside any throwaway home
    toy        apps/modular: the page built from today's pieces (build_page.py), served on a free local port, and every
               check tried in a real browser (checks/all.js; needs node and Playwright: npm install playwright and
               npx playwright install chromium). .github/workflows/toy.yml ran it on GitHub until 2027-01-01

Beside the proofs it informs, and never fails, on what manual.py finds: commands and paths GithubMaster's own documents
give that are not there (`note` lines, before the verdict).

It runs at a lower CPU priority (nice 10; GHM_VERIFY_NICE=0 for none), so a commit's gate beside it is served first.
Each proof that failed gets the tail of its output and a `next:` line, what to do about it. Exit 0 all held, 1 not.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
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
    ("start", [sys.executable, "-B", "workshop/bench/benchGHM.py", "--startgate", "--budgeted"]),
    ("blocks", [sys.executable, "-B", "workshop/bench/blocksGHM.py", "check"]),
    ("recycled", [sys.executable, "-B", "workshop/bench/smallestGHM.py", "--recycled"]),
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
    "start": "a start hook prints new bytes at every start, or nothing could be measured: move the counter or clock "
             "out of start text",
    "blocks": "each `unfed` or `loose` line names a file one piece reads and nothing writes: put the piece that writes it in "
              "that stack, or mend the name",
    "recycled": "each NEW line is a harmful call the guards now let through, or an ordinary one they now stop: mend the guard; "
                "only a miss that is meant gets a `known` reason in recycled.jsonl",
    "strain": "EMPTY: make the installer bring its file; ASLEEP: name the tool as Claude Code does today, beside the old name; BREAKS: feed the named hook that shape "
              "(strainGHM.py <piece>) and make it answer within ten seconds",
}

WINDOWS = os.name == "nt"
TOOLS = ["--install-tools"] if os.environ.get("GHM_VERIFY_INSTALL_TOOLS") == "1" else []
# the install proof's throwaway home: every folder a program reads for "home" points into it (uv's own tool folders
# too), so nothing lands in the real one and the real ghm is not replaced by the test build
INSTALL_SH = """set -e
home="$1"; shift
export HOME="$home" XDG_DATA_HOME="$home/.local/share" XDG_CONFIG_HOME="$home/.config" XDG_CACHE_HOME="$home/.cache"
export UV_TOOL_DIR="$home/.local/share/uv/tools" UV_TOOL_BIN_DIR="$home/.local/bin" PATH="$home/.local/bin:$PATH"
unset GHM_HOME
uv build -q --out-dir "$home/dist"
GHM_SOURCE="$(ls "$home"/dist/*.whl)" sh install/install.sh
ws="$home/ws"; mkdir -p "$ws"; git -C "$ws" init -q
ghm version; ghm where
ghm init "$ws" --kind existing --stack lean "$@" --yes
ghm api status "$ws"; ghm doctor "$ws"; ghm uninstall "$ws" --yes
test ! -f "$ws/config/stack.txt"
ghm new seed "$home/seeded" --purpose "a local check that a start works here"; ghm list
"""
# run with -File (after -Command every word is command text: $args was empty and the home went unset, 2026-12-31).
# install.ps1 runs as its own process: PowerShell's $HOME is read-only and set at start, so only a new process given
# USERPROFILE (and HOMEDRIVE/HOMEPATH, which 5.1 reads) takes the throwaway home for it
INSTALL_PS1 = r"""param([Parameter(Mandatory)][string]$h, [string]$tools = '')
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $h -PathType Container)) { Write-Host "no home folder given: '$h'"; exit 2 }
$h = (Resolve-Path -LiteralPath $h).Path
$env:HOME = $h; $env:USERPROFILE = $h; $env:HOMEDRIVE = Split-Path -Qualifier $h; $env:HOMEPATH = Split-Path -NoQualifier $h
$env:APPDATA = "$h\AppData\Roaming"; $env:LOCALAPPDATA = "$h\AppData\Local"
$env:UV_TOOL_DIR = "$h\.local\share\uv\tools"; $env:UV_TOOL_BIN_DIR = "$h\.local\bin"; $env:GHM_NO_SHELL_EDIT = '1'
New-Item -ItemType Directory -Force $env:APPDATA, $env:LOCALAPPDATA, $env:UV_TOOL_BIN_DIR | Out-Null
Remove-Item Env:GHM_HOME -ErrorAction SilentlyContinue; $env:PATH = "$h\.local\bin;$env:PATH"
uv build -q --out-dir "$h\dist"; if ($LASTEXITCODE) { exit 1 }
$env:GHM_SOURCE = (Get-ChildItem "$h\dist\*.whl").FullName
$shell = (Get-Process -Id $PID).Path
& $shell -NoProfile -ExecutionPolicy Bypass -File install/install.ps1; if ($LASTEXITCODE) { exit 1 }
$ws = "$h\ws"; New-Item -ItemType Directory $ws | Out-Null; git -C $ws init -q
$init = @('init', $ws, '--kind', 'existing', '--stack', 'lean') + @($tools -split ' ' | Where-Object { $_ }) + @('--yes')
foreach ($a in @(@('version'), @('where'), $init, @('api', 'status', $ws), @('doctor', $ws), @('uninstall', $ws, '--yes'))) {
  & ghm @a; if ($LASTEXITCODE) { exit 1 } }
if (Test-Path "$ws\config\stack.txt") { exit 1 }
foreach ($a in @(@('new', 'seed', "$h\seeded", '--purpose', 'a local check that a start works here'), @('list'))) {
  & ghm @a; if ($LASTEXITCODE) { exit 1 } }
"""


def powershell() -> str:
    """PowerShell 7 (pwsh) or Windows PowerShell 5.1 (powershell), whichever is here: install.ps1 supports both."""
    return shutil.which("pwsh") or shutil.which("powershell") or ""


def install_steps(tmp: str) -> list:
    """The install proof: the piece map the wheel carries, then the platform's installer into the home `tmp`."""
    steps = [(".", [sys.executable, "-B", "workshop/bench/benchGHM.py", "--map"])]
    if WINDOWS:
        script = Path(tmp) / "proof.ps1"
        script.write_text(INSTALL_PS1, encoding="utf-8-sig")        # 5.1 reads a file without a BOM as ANSI
        home = Path(tmp) / "home"
        home.mkdir(exist_ok=True)
        steps.append((".", [powershell() or "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
                            str(home), " ".join(TOOLS)]))
    else:
        home = Path(tmp) / "home"
        home.mkdir(exist_ok=True)
        steps.append((".", ["sh", "-c", INSTALL_SH, "install", str(home), *TOOLS]))
    return steps


# the toy's checks: its page served on a free port of this machine for as long as checks/all.js runs
TOY_RUN = """import os, socket, subprocess, sys, time
sock = socket.socket(); sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]; sock.close()
serve = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "-d", sys.argv[1]],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(2)
    sys.exit(subprocess.run(["node", "apps/modular/checks/all.js"], env={**os.environ, "URL": f"http://127.0.0.1:{port}/"}).returncode)
finally:
    serve.terminate()
"""


# The jobs of the retired .github/workflows/ci.yml that the seven above do not run: (name, programs or modules it
# needs (a tuple of alternatives is one need), steps(tmp) -> [(folder under ROOT, argv)], run one after another)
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
    ("install", ("uv", ("pwsh", "powershell")) if WINDOWS else ("uv", "sh"), install_steps),
    ("toy", ("node", "node:playwright"), lambda tmp: [
        (".", [sys.executable, "-B", "apps/modular/build_page.py", str(Path(tmp) / "toy")]),
        (".", [sys.executable, "-B", "-c", TOY_RUN, str(Path(tmp) / "toy")])]),
)
HINT = {"openpyxl": "pip install openpyxl", "PIL": "pip install pillow",
        "node:playwright": "npm install playwright, then npx playwright install chromium"}

INFORMS = (("manual", [sys.executable, "-B", "workshop/research/2026-12-26_wave-system/manual.py", "gone"],
            "each line is a command or a path a document gives that is not there: mend the document"),)


def missing(needs: tuple) -> list:
    """The programs (on PATH) or Python modules a FULL proof needs that this machine lacks; a tuple of names is met by
    any one of them."""
    import importlib.util

    def here(n):
        if isinstance(n, tuple):
            return any(map(here, n))
        if n.startswith("node:"):                           # a package node can require from ROOT
            return bool(shutil.which("node")) and subprocess.run(
                ["node", "-e", f"require.resolve({n[5:]!r})"], cwd=ROOT, capture_output=True).returncode == 0
        return bool(shutil.which(n) or (n.isidentifier() and importlib.util.find_spec(n)))
    return ["/".join(n) if isinstance(n, tuple) else n for n in needs if not here(n)]


def run(command: list[str], temp: str = "", cwd: Path = ROOT) -> tuple[int, list[str]]:
    # the gate's checks side by side: GithubMaster's own share nothing (the bench's selftests each use their own temp folders)
    env = {**os.environ, "GHM_GATE_JOBS": os.environ.get("GHM_GATE_JOBS") or "8"}
    if temp:
        env.update(TMPDIR=temp, TMP=temp, TEMP=temp)
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return done.returncode, (done.stdout + done.stderr).strip().splitlines() or ["(no output)"]


def full_proof(name: str, steps, run=run) -> tuple:
    """One FULL proof: (exit, output lines). The first step that fails ends it."""
    out: list = []
    with tempfile.TemporaryDirectory(prefix=f"verify-{name}-") as tmp:
        for folder, argv in steps(tmp):
            code, lines = run(argv, cwd=ROOT / folder)
            out += [f"$ {' '.join(argv[:6])}{' ...' if len(argv) > 6 else ''}"] + lines[-40:]
            if code:
                return code, out
    return 0, out or ["(nothing to run)"]


def proof_line(full: bool, skipped: list) -> str:
    """What hookkit.prove records: `verifyGHM`, `verifyGHM --full`, or `verifyGHM --full skipped=a,b` (releaseGHM reads
    the skipped names and refuses a release on them)."""
    names = ",".join(s.split(" ", 1)[0] for s in skipped)
    return "verifyGHM" + " --full" * full + (f" skipped={names}" if full and names else "")


def informed(run=run) -> list[dict]:
    """What the tools in INFORMS found, each line one finding. One that breaks says so in a line: never a failed proof."""
    out = []
    for name, command, todo in INFORMS:
        try:
            code, lines = run(command)
        except OSError as gone:
            code, lines = 1, [str(gone)]
        lines = [f"could not look (exit {code}): {lines[-1]}"] if code else [x for x in lines if x != "(no output)"]
        out.append({"name": name, "lines": lines, "next": todo if lines and not code else ""})
    return out


def main(argv: list[str], run=run, prove=hookkit.prove) -> int:
    if "--help" in argv or "-h" in argv:                # help only prints: the proofs take minutes
        print(__doc__.strip())
        return 0
    # yield the CPU, never skip: a commit's gate that a session waits on runs at full priority beside a verify (the two
    # slowed each other into a timeout on 2026-12-18); every proof still runs whole. GHM_VERIFY_NICE=0 turns it off
    tree = hookkit.work_tree(ROOT)             # the files this run proves: recorded at the end only if still these
    if hasattr(os, "nice"):                             # no os.nice on Windows
        try:
            os.nice(int(os.environ.get("GHM_VERIFY_NICE") or "10"))
        except (OSError, ValueError):
            pass
    # surface calls any new file in the system temp folder, two levels deep, a leak. The proofs beside it work there too
    # (start's ghm-apply-* locks failed it twice on 2027-01-01), so each of them gets a folder of its own below that
    # depth, made before surface looks. surface keeps the real temp folder: what it watches is unchanged
    with tempfile.TemporaryDirectory(prefix="verify-", ignore_cleanup_errors=True) as top:
        temps = {name: "" if name == "surface" else str(Path(top) / name) for name, _ in PROOFS}
        for temp in filter(None, temps.values()):
            os.mkdir(temp)
        with ThreadPoolExecutor(len(PROOFS)) as pool:
            notes = pool.submit(informed, run)
            results = list(pool.map(lambda proof: run(proof[1], temps[proof[0]]), PROOFS[:-1]))
        results.append(run(PROOFS[-1][1], temps[PROOFS[-1][0]]))
    proofs = [{"name": name, "ok": code == 0, "exit": code, "last": lines[-1],
               "next": "" if code == 0 else NEXT[name], "tail": [] if code == 0 else lines[-TAIL:]}
              for (name, _), (code, lines) in zip(PROOFS, results)]
    skipped = []
    for name, needs, steps in FULL if "--full" in argv else ():
        lack = missing(needs)
        if lack:
            skipped.append(f"{name} (no {', '.join(lack)}" + "".join(f"; {HINT[x]}" for x in lack if x in HINT) + ")")
            continue
        code, lines = full_proof(name, steps, run)
        proofs.append({"name": name, "ok": code == 0, "exit": code, "last": lines[-1],
                       "next": "" if code == 0 else f"the step above it failed: run it alone ({name} in FULL)",
                       "tail": [] if code == 0 else lines[-TAIL:]})
    failed = [proof["name"] for proof in proofs if not proof["ok"]]
    recorded = ""
    # a --full run that could run none of FULL proved no more than PROOFS: it is recorded as that, never as --full
    full = "--full" in argv and len(skipped) < len(FULL)
    if not failed and tree and hookkit.work_tree(ROOT) == tree:
        recorded = prove(ROOT, proof_line(full, skipped))
    if "--json" in argv:
        print(json.dumps({"ok": not failed, "proofs": proofs, "informs": notes.result(), "skipped": skipped,
                          "recorded": recorded}, indent=1))
        return 1 if failed else 0
    for proof in proofs:
        print(f"{'ok  ' if proof['ok'] else 'FAIL'}  {proof['name']:8} {proof['last']}")
    for proof in proofs:
        if not proof["ok"]:
            print(f"\n--- {proof['name']} (exit {proof['exit']}), last {len(proof['tail'])} lines:")
            print("\n".join(proof["tail"]))
            print(f"next: {proof['next']}")
    for note in notes.result():
        print(f"note  {note['name']:8} {len(note['lines'])} to look at (informs, fails nothing)")
        print("".join(f"      {line}\n" for line in note["lines"]) + (f"      next: {note['next']}\n" if note["next"] else ""), end="")
    if skipped:
        print(f"skip  {len(skipped)} full proof(s) this machine cannot run: {'; '.join(skipped)}")
    if not failed:
        print(f"proof recorded for tree {recorded[:12]} (pre-push reads it)" if recorded else
              "proof NOT recorded: the files changed while it ran (or git could not say); run it again before a push")
    print(f"\nVERIFY FAILED: {', '.join(failed)}" if failed else f"VERIFY OK ({len(proofs)} proofs)")
    return 1 if failed else 0


def selftest() -> int:
    """main() with stand-in proofs: what manual.py says is shown and moves no verdict; a failed proof still does. The
    FULL table's shape, missing(), full_proof()'s stop at the first failing step, the proof line a skip leaves, and
    that the install script gets its home (a real PowerShell only where one is). Never runs a real proof or records
    one (the bench runs this file's --selftest inside the gate, which verify itself runs)."""
    os.environ["GHM_VERIFY_NICE"] = "0"
    bad, lent = [], {}
    proved = []

    def told(argv, manual, gate=0):
        def fake(command, temp="", cwd=ROOT):
            words = " ".join(command)
            lent[words] = temp and (os.path.isdir(temp), Path(temp).parent.parent == Path(tempfile.gettempdir()), temp)
            return manual if "manual.py gone" in words else (gate if "check_gate.py" in words else 0, ["said"])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = main(argv, fake, prove=lambda top, by: proved.append(by) or "")
        return code, out.getvalue()
    bad += [f"FULL name {n!r} twice or shared with a proof" for n in {f[0] for f in FULL}
            if [f[0] for f in FULL].count(n) > 1 or n in dict(PROOFS)]
    bad += ["missing() did not name an absent program"] * (missing(("no-such-program-ghm",)) != ["no-such-program-ghm"])
    bad += ["missing() named a module that is here"] * bool(missing(("json",)))
    bad += ["missing() wanted every one of a set of alternatives"] * bool(missing((("no-such-program-ghm", "json"),)))
    ok = full_proof("t", lambda tmp: [(".", [sys.executable, "-c", "print('one')"])])
    stop = full_proof("t", lambda tmp: [(".", [sys.executable, "-c", "raise SystemExit(3)"]),
                                        (".", [sys.executable, "-c", "print('never')"])])
    bad += [f"full_proof gave {ok}"] * (ok[0] != 0 or "one" not in ok[1])
    bad += [f"full_proof went on after a failed step: {stop}"] * (stop[0] != 3 or any("never" in x for x in stop[1]))
    bad += ["a skipped FULL job is not in the proof line"] * (
        proof_line(True, ["desktop (no cargo)", "install (no uv)"]) != "verifyGHM --full skipped=desktop,install"
        or proof_line(True, []) != "verifyGHM --full" or proof_line(False, []) != "verifyGHM")
    with tempfile.TemporaryDirectory() as tmp:
        steps = install_steps(tmp)
        bad += ["the install proof does not make the piece map first"] * ("--map" not in steps[0][1])
        last = steps[-1][1]
        bad += ["the install script is not handed its home as an argument"] * (
            str(Path(tmp) / "home") not in last or "-Command" in last or (WINDOWS and "-File" not in last))
        shell = powershell()
        if shell:                                   # the real thing: -File hands the script its argument
            (Path(tmp) / "arg.ps1").write_text("param([string]$h) if ($h -eq 'x y') { exit 0 } else { exit 4 }\n",
                                               encoding="utf-8-sig")
            code = subprocess.run([shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(Path(tmp) / "arg.ps1"),
                                   "x y"], capture_output=True).returncode
            bad += [f"{shell} -File did not hand the script its argument (exit {code})"] * (code != 0)
    found = "a.md:3: no x.py   [python x.py]"
    code, text = told([], (0, [found]))
    bad += ["a dead reference is not shown, or changed the verdict"] * (code != 0 or found not in text or not text.endswith(f"\nVERIFY OK ({len(PROOFS)} proofs)\n"))
    own = [lent[" ".join(command)] for name, command in PROOFS if name != "surface"]
    bad += ["a proof beside surface has no temp folder of its own"] * (not all(x and x[0] and x[1] for x in own) or len(set(own)) != len(own))
    bad += ["surface no longer watches the real temp folder"] * (lent[" ".join(dict(PROOFS)["surface"])] != "")
    code, text = told([], (1, ["Traceback", "broke"]))
    bad += ["a manual.py that broke is not named, or failed verify"] * (code != 0 or "could not look (exit 1): broke" not in text)
    code, text = told([], (0, ["(no output)"]), gate=1)
    bad += ["a failed proof did not fail verify"] * (code != 1 or "VERIFY FAILED: gate" not in text or "0 to look at" not in text)
    code, text = told(["--json"], (0, [found]))
    bad += ["--json lacks the finding"] * (code != 0 or [x["lines"] for x in json.loads(text)["informs"]] != [[found]])
    bad += ["the selftest reached the real proof record"] * (proved and not all(p == "verifyGHM" for p in proved))
    real_missing = globals()["missing"]
    globals()["missing"] = lambda needs: ["all-gone"]                  # a machine with none of FULL's programs
    try:
        proved.clear()
        code, text = told(["--full"], (0, []))
    finally:
        globals()["missing"] = real_missing
    bad += [f"a --full run that skipped every FULL job was recorded as {proved}"] * (code != 0 or proved != ["verifyGHM"])
    bad += ["the toy's checks are not a FULL job (toy.yml is gone)"] * ("toy" not in {f[0] for f in FULL})
    code, text = told(["--help"], (0, [found]), gate=1)
    bad += ["--help ran the proofs"] * (code != 0 or text.strip() != __doc__.strip())
    for item in bad:
        print("  " + item)
    print("VERIFYGHM SELFTEST " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
