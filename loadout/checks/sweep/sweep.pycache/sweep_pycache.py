"""PostToolUse hook: after a shell command that ran Python, the __pycache__ folders it left in the repo are removed.

    PostToolUse hook (Bash):  python -S -B .claude/hooks/sweep_pycache.py
    python sweep_pycache.py --selftest

sweep.project's neighbour: that one reports a stray file at the end, this one takes away the commonest stray
as soon as it lands. A command naming python, python3, py, pytest or pip is followed by a walk of the checkout
(git's top), skipping .git, node_modules and any virtual environment (a folder holding pyvenv.cfg, or named
.venv, venv, env, site-packages). Each __pycache__ found that holds only .pyc files is deleted: Python remakes
them when it needs them, and a check that counts files, or a twin finder, never sees them. A folder with
anything else in it is left. Silent: says nothing, costs no tokens. At most 5 seconds of walking.
"""

from __future__ import annotations

import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

PYTHON = re.compile(r"(?:^|[\s;&|(/])(?:python[\d.]*|py|pytest|pip[\d.]*)(?:\.exe)?(?=\s|$)")
SKIP = {".git", "node_modules", ".venv", "venv", "env", "site-packages", ".tox", ".nox"}


def sweep(top: Path, seconds: float = 5.0) -> list:
    gone, stack, end = [], [top], time.monotonic() + seconds
    while stack and time.monotonic() < end:
        here = stack.pop()
        try:
            kids = [p for p in here.iterdir() if p.is_dir() and not p.is_symlink()]
        except OSError:
            continue
        for kid in kids:
            if kid.name == "__pycache__":
                try:
                    if all(f.is_file() and f.suffix == ".pyc" for f in kid.iterdir()):
                        shutil.rmtree(kid)
                        gone.append(kid)
                except OSError:
                    pass
            elif kid.name not in SKIP and not (kid / "pyvenv.cfg").exists():
                stack.append(kid)
    return gone


def reply(ev: dict) -> dict | None:
    if PYTHON.search(kit.command(ev)):
        sweep(kit.root(ev))
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    for rel in ("a/__pycache__/x.cpython-312.pyc", "a/b/__pycache__/y.pyc", "venv/lib/__pycache__/z.pyc",
                "keep/__pycache__/notes.txt", ".git/__pycache__/q.pyc", "env2/pyvenv.cfg", "env2/__pycache__/w.pyc"):
        (top / rel).parent.mkdir(parents=True, exist_ok=True)
        (top / rel).write_text("x", encoding="utf-8")
    reply({"tool_input": {"command": "ls -la"}, "cwd": str(top)})
    bad += ["swept after a command with no Python"] * (not (top / "a/__pycache__").exists())
    (top / "plain.txt").write_text("x", encoding="utf-8")       # a file beside the folders: not walked as one
    gone = sweep(top)
    bad += ["sweep returned no removed folders"] * (sorted(p.relative_to(top).as_posix() for p in gone) != ["a/__pycache__", "a/b/__pycache__"])
    for rel in ("a/__pycache__/x.cpython-312.pyc", "a/b/__pycache__/y.pyc"):      # put them back for the hook's own run
        (top / rel).parent.mkdir(parents=True, exist_ok=True)
        (top / rel).write_text("x", encoding="utf-8")
    reply({"tool_input": {"command": "cd x && python3 -m pytest -q"}, "cwd": str(top)})
    for rel, kept in (("a/__pycache__", False), ("a/b/__pycache__", False), ("venv/lib/__pycache__", True),
                      ("keep/__pycache__", True), (".git/__pycache__", True), ("env2/__pycache__", True)):
        bad += [f"{rel}: kept={not kept}"] * ((top / rel).exists() != kept)
    for cmd, hit in (("py -3 x.py", True), ("C:/Python312/python.exe a.py", True), ("echo pyproject", False),
                     ("grep python README.md", True), ("npm test", False)):
        bad += [f"{cmd!r}: matched={not hit}"] * (bool(PYTHON.search(cmd)) != hit)
    outside = kit.sandbox() / "__pycache__"                    # another checkout's, reached from this one by a link
    outside.mkdir()
    (outside / "o.pyc").write_text("x", encoding="utf-8")
    try:
        (top / "linked").symlink_to(outside.parent, target_is_directory=True)
    except OSError:
        pass                                                   # Windows without the right to make links: none to follow
    else:
        sweep(top)
        bad += ["a linked folder was followed out of the checkout"] * (not outside.is_dir())
    return kit.report("SWEEP.PYCACHE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
