"""Stores a command's output as a golden snapshot and fails when a later run prints something else.

    python -S -B .claude/hooks/golden_snap.py add <name> -- <command>     store the command and its output
    python -S -B .claude/hooks/golden_snap.py check                       rerun every stored command; exit 1 on a change
    python -S -B .claude/hooks/golden_snap.py update <name>               rerun one and keep the new output
    python golden_snap.py --selftest

A snapshot is tests/golden/<name>.txt: a first line `# command: <command>`, then stdout and stderr of the command
run from the repo root. `check` is a gate check: it prints a short diff for each snapshot that changed and exits 1.
A deliberate change is accepted with `update <name>`. Silent and exit 0 when there are no snapshots.
"""

from __future__ import annotations

import difflib
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

HEAD = "# command: "
SHOWN = 12          # diff lines per snapshot


def folder(top: Path) -> Path:
    return top / "tests" / "golden"


def make(top: Path, command: str) -> str:
    done = subprocess.run(command, shell=True, cwd=str(top), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)
    return HEAD + command + "\n" + (done.stdout + done.stderr).replace("\r\n", "\n")


def store(top: Path, name: str, command: str) -> Path:
    if not re.fullmatch(r"[\w.-]+", name):
        raise SystemExit(f"REFUSED: the name {name!r} must be letters, digits, _ . - only.")
    path = folder(top) / f"{name}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(make(top, command), encoding="utf-8", newline="\n")
    return path


def check(top: Path) -> list:
    """The report lines for each snapshot whose command now prints something else."""
    out = []
    for path in sorted(folder(top).glob("*.txt")):
        old = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        if not old.startswith(HEAD):
            continue
        command = old.split("\n", 1)[0][len(HEAD):]
        try:
            now = make(top, command)
        except subprocess.SubprocessError as why:
            now = f"{HEAD}{command}\n[could not run: {why}]\n"
        if now != old:
            rows = [r for r in difflib.unified_diff(old.splitlines(), now.splitlines(), "stored", "now", lineterm="", n=0)]
            out += [f"golden.snap: {path.name} changed ({command}); `golden_snap.py update {path.stem}` keeps the new output:"]
            out += ["  " + r for r in rows[:SHOWN]] + [f"  ... {len(rows) - SHOWN} more lines"] * (len(rows) > SHOWN)
    return out


def selftest() -> int:
    top = kit.sandbox()
    py = f'"{sys.executable}" -S -B -c'
    path = store(top, "hello", f"{py} \"print('one')\"")
    bad = ["header missing"] * (not path.read_text(encoding="utf-8").startswith(HEAD))
    bad += ["unchanged snapshot reported"] * bool(check(top))
    (top / "x.txt").write_text("a", encoding="utf-8")
    changed = store(top, "other", f"{py} \"print(open('x.txt').read())\"")
    (top / "x.txt").write_text("b", encoding="utf-8")
    said = "\n".join(check(top))
    bad += ["change not reported"] * ("other.txt changed" not in said or "+b" not in said or "hello" in said)
    store(top, "other", f"{py} \"print(open('x.txt').read())\"")
    bad += ["update did not accept"] * bool(check(top))
    bad += ["bad name accepted"] * (not _refused(top))
    return kit.report("GOLDEN SNAP", bad)


def _refused(top: Path) -> bool:
    try:
        store(top, "../evil", "echo x")
    except SystemExit:
        return True
    return False


def main(args: list) -> int:
    top = kit.root({"cwd": os.getcwd()})
    cut = args.index("--") if "--" in args else len(args)
    word, names, command = (args[:1] or [""])[0], args[1:cut], " ".join(args[cut + 1:])
    if word == "check":
        said = check(top)
        print("\n".join(said))
        return 1 if said else 0
    if word == "add" and len(names) == 1 and command:
        print("stored " + str(store(top, names[0], command).relative_to(top)))
        return 0
    if word == "update" and len(names) == 1 and (folder(top) / f"{names[0]}.txt").is_file():
        old = (folder(top) / f"{names[0]}.txt").read_text(encoding="utf-8").split("\n", 1)[0]
        print("updated " + str(store(top, names[0], old[len(HEAD):]).relative_to(top)))
        return 0
    print("usage: golden_snap.py add <name> -- <command> | check | update <name>")
    return 2


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
