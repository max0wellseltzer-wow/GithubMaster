"""hookchain: GithubMaster's git hooks that share one name (pre-commit) all run, whichever was installed last.

    from hookchain import add, others          add(repo, name, scripts) in an installer; others(name, __file__) in the hook
    python -B loadout/kits/hookchain.py --selftest

Why: settings_merge.git_hook writes a hook that runs one script, so the second piece to be installed took the first one's
place without a word: unfiltered.commit put after secrets.githook left a repo whose commits were no longer searched for
keys (found while the 52 waves were joined, 2027-01-01). add() notes in <git folder>/ghm-githooks/<name>.list which scripts
have been there; the one the hook runs then runs the others. Not covered: a piece that calls git_hook itself and is installed
last (secrets.githook, mainpush.githook) runs alone again, until a piece that uses add() is installed after it;
and after gate.base --commits it is left alone, as it says.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

RUNNING = "GHM_HOOKCHAIN"           # set for the scripts a hook starts: they answer for themselves only
RUNS = re.compile(r'-S -B "[^"]*/ghm-githooks/([\w.-]+\.py)"')


GATE = "Installed by gate.base --commits"


def asked(repo: Path, *args: str) -> Path:
    return repo / subprocess.run(["git", "rev-parse", *args], cwd=repo, capture_output=True, text=True).stdout.strip()


def add(repo: Path, name: str, scripts: list) -> str:
    """settings_merge.git_hook, and the GithubMaster script that hook ran until now goes on running. Where gate.base --commits
    has taken over git's hooks (.githooks/), the hook goes where the gate runs it: <name>.theirs."""
    import settings_merge
    repo = Path(repo).resolve()
    kept, runs_from = asked(repo, "--git-common-dir"), asked(repo, "--git-path", "hooks")
    gate, theirs = runs_from / name, runs_from / f"{name}.theirs"
    words = lambda page: page.read_text(encoding="utf-8", errors="replace") if page.is_file() else ""  # noqa: E731
    behind = GATE in words(gate) and (not theirs.is_file() or settings_merge.our_git_hook(words(theirs)))
    was = RUNS.findall(words(theirs if behind else gate))
    held = {key: os.environ.get(key) for key in ("GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0")}
    if behind:                                    # written in git's own folder as ever, then put where the gate looks
        os.environ.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.hooksPath", GIT_CONFIG_VALUE_0=(kept / "hooks").as_posix())
    try:
        said = settings_merge.git_hook(repo, name, [*scripts, Path(__file__)])
    finally:
        for key, value in held.items():
            os.environ.pop(key, None) if value is None else os.environ.update({key: value})
    if " written: " in said:
        if behind:
            shutil.copy(kept / "hooks" / name, theirs)
            said = f"{name} written: {theirs} (the gate runs it after its checks)"
        page = kept / "ghm-githooks" / f"{name}.list"
        page.write_text("\n".join(dict.fromkeys([*words(page).split(), *was, Path(scripts[0]).name])) + "\n", encoding="utf-8", newline="\n")
    return said


def others(name: str, me: str) -> int:
    """Run the other scripts noted for this hook; the first exit code that is not 0. A noted script that is gone stops the
    commit: a guard that vanished must not pass for one that found nothing."""
    page = Path(me).resolve().parent / f"{name}.list"
    if os.environ.get(RUNNING) or not page.is_file():
        return 0
    worst = 0
    for script in page.read_text(encoding="utf-8").split():
        if script != Path(me).name:
            done = subprocess.run([sys.executable, "-S", "-B", str(page.parent / script)], env={**os.environ, RUNNING: "1"})
            worst = worst or done.returncode
    return worst


def selftest() -> int:
    import itertools
    import tempfile
    loadout = Path(__file__).resolve().parents[1]
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    os.environ.pop(RUNNING, None)
    pieces = {"key": "secrets/secrets.githook", "made": "secrets/secrets.generated", "mark": "unfiltered/unfiltered.commit"}
    word, bad = "f3a9" * 16, []
    stops = {"key": "T = 'ghp_" + "a" * 36 + "'\n", "made": f"P = '{word}'\n", "mark": "# BLOCK_" + "de115a1d\n"}
    pieces["gate"] = "../checks/gate/gate.base"                        # takes over git's hooks folder, wherever it comes
    for order in itertools.permutations(pieces):
        with tempfile.TemporaryDirectory() as tmp:
            run = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],  # noqa: E731
                                            cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace")  # noqa: B023
            run("init", "-q")
            for piece in (*order, order[-1]):                         # the last one twice: installed again is the same
                done = subprocess.run([sys.executable, "-B", str(loadout / "guards" / pieces[piece] / "install.py"), tmp,
                                       *["--check=git --version", "--commits"][:2 * (piece == "gate")]], capture_output=True, text=True)
                bad += [f"{piece} was not installed: {done.stderr[-200:]}"] * (done.returncode != 0)
            Path(tmp, "ghm-shut.env").write_text(f"POSTGRES_PASSWORD={word}\n", encoding="utf-8")
            Path(tmp, ".gitignore").write_text("ghm-shut.env\n", encoding="utf-8")
            last = [piece for piece in order if piece != "gate"][-1]
            held = ["key"] if last == "key" and order.index("key") < order.index("gate") else list(stops)   # secrets.githook last, alone: said above
            for piece in held:
                Path(tmp, "a.py").write_text(stops[piece], encoding="utf-8")
                run("add", "a.py")
                bad += [f"installed {' then '.join(order)}: what {pieces[piece]} stops was committed"] * (run("commit", "-qm", "x").returncode == 0)
            Path(tmp, "a.py").write_text("x = 1\n", encoding="utf-8")
            run("add", "a.py")
            done = run("commit", "-qm", "clean")
            bad += [f"installed {' then '.join(order)}: a clean commit was stopped: {done.stderr[-200:]}"] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("HOOKCHAIN FAILED" if bad else "HOOKCHAIN OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else print(__doc__))
