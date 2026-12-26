"""delta_check.py: every NEW piece's installer has `nearest: <piece>; delta: <one sentence>` in its docstring, and the piece exists.

    python -S -B .claude/hooks/delta_check.py       exit 0 when all pass (or no installer is new), 1 with the faults
    python delta_check.py --selftest

A check for GithubMaster itself and no other project: it judges only kits|guards|checks/.../<name.variant>/install.py.
New = such a file that git shows as added or untracked (porcelain A, ?? or AM). Its docstring must hold a line
`nearest: <piece>; delta: <sentence>`. <piece> must be a folder or a .py file of that name in the checkout (.git,
node_modules and .claude left out). `nearest: none (<reason>)` is let through when it gives a reason; it is read,
never refused for being none. Reads only; it never writes, and it prints nothing but the faults and one OK line.
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LINE = re.compile(r"^\s*nearest:\s*(.+?)\s*(?:;|$)\s*(?:delta:\s*(.*))?$", re.M | re.I)
PIECE = re.compile(r"(?:^|/)(?:kits|guards|checks)/(?:.+/)?[\w-]+\.[\w-]+/install\.py$")
SKIP = {".git", "node_modules", ".claude"}


def added(top: Path) -> list[Path]:
    out = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=top, capture_output=True, text=True).stdout
    return [top / x[3:].strip().strip('"') for x in out.splitlines() if x[:2].strip() in ("A", "??", "AM") and PIECE.search(x[3:].strip().strip('"'))]


def exists(top: Path, name: str) -> bool:
    for here, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if d not in SKIP]
        if name in dirs or f"{name}.py" in files:
            return True
    return False


def fault(top: Path, path: Path) -> str:
    try:
        doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or ""
    except (OSError, SyntaxError, ValueError) as why:
        return f"{path.name} cannot be read: {why}"
    got = LINE.search(doc)
    if not got:
        return "has no line `nearest: <piece>; delta: <one sentence>` in its docstring"
    near, delta = got.group(1).strip("`' "), (got.group(2) or "").strip()
    if near.lower().startswith("none"):
        return "" if re.search(r"\(.{4,}\)|[-:]\s*\S{4,}", near + " " + delta) else "says nearest: none with no reason"
    if not delta:
        return f"names {near} but states no delta"
    return "" if exists(top, near) else f"names a nearest piece that does not exist: {near}"


def check(top: Path) -> list[str]:
    return [f"{p.relative_to(top).as_posix()}: {fault(top, p)}" for p in added(top) if fault(top, p)]


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # a throwaway repo takes no config of the machine
    top = Path(tempfile.mkdtemp(prefix="delta-"))
    run = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=top, capture_output=True)
    run("init", "-q")
    (top / "kits" / "old.one").mkdir(parents=True)
    (top / "kits" / "old.one" / "install.py").write_text('"""old"""\n', encoding="utf-8")
    run("add", "."), run("commit", "-qm", "t")
    bad = [f"an old installer was judged: {check(top)}"] * bool(check(top))

    def make(name: str, doc: str) -> None:
        (top / "kits" / name).mkdir(parents=True, exist_ok=True)
        (top / "kits" / name / "install.py").write_text(f'"""{doc}"""\n', encoding="utf-8")

    make("new.ok", "Adds x.\n\nnearest: old.one; delta: it also does y.\n")
    bad += [f"a good docstring failed: {check(top)}"] * bool(check(top))
    make("new.none", "Adds x.\n\nnearest: none (nothing here reads transcripts); delta: all of it.\n")
    bad += [f"a reasoned none failed: {check(top)}"] * bool(check(top))
    make("new.missing", "Adds x.\n")
    make("new.ghost", "Adds x.\n\nnearest: ghost.piece; delta: z.\n")
    make("new.bare", "Adds x.\n\nnearest: none; delta: z.\n")
    got = "\n".join(check(top))
    bad += [f"missing line not found: {got!r}"] * ("new.missing/install.py: has no line" not in got)
    bad += [f"a ghost piece passed: {got!r}"] * ("does not exist: ghost.piece" not in got)
    bad += [f"none with no reason passed: {got!r}"] * ("new.bare/install.py: says nearest: none with no reason" not in got)
    bad += [f"judged a good one: {got!r}"] * ("new.ok" in got or "new.none" in got)
    # 2026-12-24: an ordinary project's own install.py was refused for want of the line
    for plain in ("install.py", "tools/install.py", "deploy/v1.2/install.py"):
        (top / plain).parent.mkdir(parents=True, exist_ok=True)
        (top / plain).write_text('"""Installs the app."""\n', encoding="utf-8")
    bad += [f"judged an install.py that is no piece's: {check(top)}"] * ("Installs" in str(check(top)) or len(check(top)) != 3)
    for item in bad:
        print("  " + item)
    print("lift.delta FAILED" if bad else "lift.delta OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    faults = check(Path.cwd())
    print("\n".join(["delta_check: new installers need `nearest: <piece>; delta: <sentence>`", *faults]) if faults else "delta_check OK")
    sys.exit(1 if faults else 0)
