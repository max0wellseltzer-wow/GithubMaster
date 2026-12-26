"""goldenGHM - GithubMaster's own proof method lent to any repo: `ghm surface <repo>`.

    ghm surface <repo> propose [--add]          the repo's own command-line programs found, each run twice with --help:
                                                the ones that answer the same both times, as `add` lines (--add stores them)
    ghm surface <repo> add <name> -- <command>  pin what a command prints, run from the repo's root
    ghm surface <repo> check                    run every pinned command again; SURFACE HOLDS, or a short diff and exit 1
    ghm surface <repo> update <name>            keep a deliberate change
    python loadout/goldenGHM.py --selftest

GithubMaster is judged by what `ghm` prints (CONTRACT.md, workshop/bench/surfaceGHM.py): while every snapshot holds,
the inside may be rewritten. The golden.snap kit carries the same idea into a workspace as an installed gate check.
This needs no install: it runs that kit's code against any folder, so assay, autotrade.2 or a repo on loan gets a
pinned surface in one call, kept in <repo>/tests/golden/ beside its code (the kit's own place, so installing the kit
later finds them). `propose` is what nobody writes by hand: it reads the repo's tracked Python files that run as
programs (a `__main__` guard and argparse or sys.argv) and keeps each whose `--help` answers the same twice.
`ghm bisect <repo> --check "ghm surface <repo> check"` then finds the commit that changed a pinned output.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE / "kits" / "test" / "golden" / "golden.snap" / "golden_snap.py"
MOST = 20                  # programs proposed at most
PROGRAM = re.compile(r"""if\s+__name__\s*==\s*['"]__main__['"]""")
TAKES_ARGS = re.compile(r"\bargparse\b|\bsys\.argv\b|\bclick\b|\btyper\b")
SKIP = re.compile(r"(^|/)(tests?|test_[^/]*|conftest\.py|setup\.py|\.claude|node_modules|vendor|archived?)(/|$)")


def run_golden(repo: Path, *args: str) -> int:
    return subprocess.run([sys.executable, "-S", "-B", str(KIT), *args], cwd=str(repo)).returncode


def programs(repo: Path) -> list[str]:
    files = subprocess.run(["git", "-C", str(repo), "ls-files", "*.py"], capture_output=True, text=True).stdout.split("\n")
    out = []
    for rel in filter(None, files):
        if SKIP.search(rel):
            continue
        try:
            text = (repo / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if PROGRAM.search(text) and TAKES_ARGS.search(text):
            out.append(rel)
    return out


def snap_name(rel: str) -> str:
    return re.sub(r"[^\w.-]+", "-", rel[:-3] if rel.endswith(".py") else rel).strip("-") + "-help"


def propose(repo: Path) -> list[tuple[str, str]]:
    """(name, command) for each program whose --help answers, the same twice, with exit 0."""
    found = []
    for rel in programs(repo):
        command = f"python -I -B {rel} --help"
        said = []
        for _ in range(2):
            try:
                done = subprocess.run(command, shell=True, cwd=str(repo), capture_output=True, text=True,
                                      encoding="utf-8", errors="replace", timeout=20, stdin=subprocess.DEVNULL)
                said.append((done.returncode, done.stdout + done.stderr))
            except subprocess.TimeoutExpired:
                said.append((None, ""))
        if said[0] == said[1] and said[0][0] == 0 and said[0][1].strip():
            found.append((snap_name(rel), command))
        if len(found) >= MOST:
            break
    return found


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", "init", "-q", "--template=", str(repo)], env=env, check=True)
        (repo / "tool.py").write_text("import argparse\nif __name__ == '__main__':\n    argparse.ArgumentParser(prog='tool').parse_args()\n")
        (repo / "clock.py").write_text("import sys, time\nif __name__ == '__main__':\n    print(sys.argv, time.time())\n")
        (repo / "lib.py").write_text("X = 1\n")
        (repo / "tests").mkdir()
        (repo / "tests" / "run.py").write_text("import sys\nif __name__ == '__main__':\n    print(sys.argv)\n")
        subprocess.run(["git", "-C", str(repo), "add", "."], env=env, check=True)
        assert sorted(programs(repo)) == ["clock.py", "tool.py"], programs(repo)
        got = propose(repo)
        assert got == [("tool-help", "python -I -B tool.py --help")], f"a changing or silent program was proposed: {got}"
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as said:
            main([str(repo), "check"])
        assert "NOTHING PINNED" in said.getvalue(), f"nothing pinned was called holding: {said.getvalue()}"
        assert snap_name("a/b c.py") == "a-b-c-help"
    print("goldenGHM selftest OK")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) < 2 or argv[1] not in ("propose", "add", "check", "update"):
        print(__doc__.split("\n\n")[1])
        return 2
    repo, word, rest = Path(argv[0]).resolve(), argv[1], argv[2:]
    if not repo.is_dir():
        print(f"REFUSED: {repo.as_posix()} is not a folder")
        return 2
    if word == "propose":
        found = propose(repo)
        for name, command in found:
            if "--add" in rest:
                run_golden(repo, "add", name, "--", command)
            else:
                print(f"ghm surface {repo.as_posix()} add {name} -- {command}")
        print(f"{len(found)} programs answer the same twice" + ("; stored in tests/golden/" if "--add" in rest and found else
                                                              "" if not found else "; --add stores them"))
        return 0
    if word == "check":
        code = run_golden(repo, "check")
        pinned = len(list((repo / "tests" / "golden").glob("*.txt")))
        print("SURFACE CHANGED" if code else f"SURFACE HOLDS: {pinned} pinned commands print what they did" if pinned else
              "NOTHING PINNED: no command is held here yet; `ghm surface <ws> propose` finds some")
        return code
    return run_golden(repo, word, *rest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
