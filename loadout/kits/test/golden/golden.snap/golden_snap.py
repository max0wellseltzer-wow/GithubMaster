"""Stores a command's output as a golden snapshot and fails when a later run prints something else.

    python -S -B .claude/hooks/golden_snap.py add <name> -- <command>     store the command and its output
    python -S -B .claude/hooks/golden_snap.py check                       rerun every stored command; exit 1 on a change
    python -S -B .claude/hooks/golden_snap.py update <name>               rerun one and keep the new output
    python golden_snap.py --selftest

A snapshot is tests/golden/<name>.txt: a first line `# command: <command>`, a second `# exit: <code>`, then stdout
and stderr of the command run from the repo root (one stored without the second line is compared without it).
`check` is a gate check: it prints a short diff for each snapshot that changed and exits 1.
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

HEAD, CODE = "# command: ", "# exit: "
SHOWN = 12          # diff lines per snapshot


def folder(top: Path) -> Path:
    return top / "tests" / "golden"


def make(top: Path, command: str) -> str:
    done = subprocess.run(command, shell=True, cwd=str(top), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)
    return f"{HEAD}{command}\n{CODE}{done.returncode}\n" + (done.stdout + done.stderr).replace("\r\n", "\n")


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
        if not (old.split("\n") + [""])[1].startswith(CODE):      # stored before the exit code was
            now = re.sub(rf"\n{CODE}-?\d+(?=\n)", "", now, count=1)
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
    store(top, "other", f"{py} \"print(open('x.txt').read())\"")
    (top / "x.txt").write_text("b", encoding="utf-8")
    said = "\n".join(check(top))
    bad += ["change not reported"] * ("other.txt changed" not in said or "+b" not in said or "hello" in said)
    store(top, "other", f"{py} \"print(open('x.txt').read())\"")
    bad += ["update did not accept"] * bool(check(top))
    bad += ["bad name accepted"] * (not _refused(top))
    (top / "code.txt").write_text("0", encoding="utf-8")
    store(top, "code", f"{py} \"print('same'); raise SystemExit(int(open('code.txt').read()))\"")
    (top / "code.txt").write_text("3", encoding="utf-8")
    bad += ["a new exit code with the same output was not reported"] * ("code.txt changed" not in "\n".join(check(top)))
    old = folder(top) / "code.txt"
    old.write_text(old.read_text(encoding="utf-8").replace("# exit: 0\n", ""), encoding="utf-8", newline="\n")
    bad += ["a snapshot stored without an exit line was reported"] * ("code.txt changed" in "\n".join(check(top)))
    old.unlink()
    me = [sys.executable, "-S", "-B", str(Path(__file__).resolve())]

    def cli(*words):
        return subprocess.run([*me, *words], cwd=top, capture_output=True, text=True, timeout=60)
    (top / "y.txt").write_text("1\n", encoding="utf-8")
    cmd = f"{py} \"print(open('y.txt').read().strip())\""
    added = cli("add", "viacli", "--", cmd)
    bad += [f"add: {added.returncode} {added.stdout!r}"] * (added.returncode != 0 or added.stdout.strip() != "stored tests/golden/viacli.txt")
    bad += ["add made no snapshot of the output"] * (not (top / "tests/golden/viacli.txt").is_file() or
                                                     (top / "tests/golden/viacli.txt").read_text(encoding="utf-8") != HEAD + cmd + "\n# exit: 0\n1\n")
    quiet = cli("check")
    bad += [f"check on an unchanged snapshot: {quiet.returncode} {quiet.stdout!r}"] * (quiet.returncode != 0 or quiet.stdout.strip() != "")
    (top / "y.txt").write_text("2\n", encoding="utf-8")
    loud = cli("check")
    bad += [f"check on a changed snapshot: {loud.returncode} {loud.stdout!r}"] * (loud.returncode != 1 or "viacli.txt changed" not in loud.stdout)
    kept = cli("update", "viacli")
    bad += [f"update: {kept.returncode} {kept.stdout!r}"] * (kept.returncode != 0 or kept.stdout.strip() != "updated tests/golden/viacli.txt")
    bad += ["update did not keep the new output"] * (not (top / "tests/golden/viacli.txt").read_text(encoding="utf-8").endswith("\n2\n"))
    bad += ["check after update still failed"] * (cli("check").returncode != 0)
    for words in ((), ("add",), ("add", "nocmd"), ("add", "a", "b", "--", "echo"), ("update", "nosuchsnap"), ("update",), ("bogus",)):
        gave = cli(*words)
        bad += [f"{words}: not exit 2 with a usage line ({gave.returncode})"] * (gave.returncode != 2 or "usage: golden_snap.py" not in gave.stdout)
    many = f"{py} \"print(open('z.txt').read())\""
    (top / "z.txt").write_text("".join(f"old {n}\n" for n in range(40)), encoding="utf-8")
    store(top, "many", many)
    (top / "z.txt").write_text("".join(f"new {n}\n" for n in range(40)), encoding="utf-8")
    long = [l for l in "\n".join(check(top)).splitlines() if "many.txt" in l or l.startswith("  ")]
    bad += [f"a long diff was not cut to {SHOWN} lines and a count: {len(long)} lines"] * (
        len(long) != SHOWN + 2 or not long[-1].strip().endswith("more lines"))
    here = HERE / "install.py"       # in GithubMaster: install copies the tool, wires the gate to run the check list at session end
    if here.is_file():
        import tempfile
        repo = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, "-B", str(here), str(repo)], capture_output=True, timeout=60)
        bad += [f"install did not place {n}" for n in ("golden_snap.py", "hookkit.py") if not (repo / ".claude" / "hooks" / n).is_file()]
        wired = (repo / ".claude" / "settings.json").read_text(encoding="utf-8") if (repo / ".claude" / "settings.json").is_file() else ""
        bad += ["install did not wire the gate to run the check list at session end"] * ("check_gate.py" not in wired)
        listed = (repo / "config" / "checks.txt").read_text(encoding="utf-8") if (repo / "config" / "checks.txt").is_file() else ""
        bad += ["install did not add the check line once"] * (listed.count("python -S -B .claude/hooks/golden_snap.py check") != 1)
        allowed = (repo / "config" / "allowed-new.txt").read_text(encoding="utf-8") if (repo / "config" / "allowed-new.txt").is_file() else ""
        bad += ["install did not allow new files in tests/golden/"] * ("tests/golden/*" not in allowed)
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
        print("stored " + store(top, names[0], command).relative_to(top).as_posix())
        return 0
    if word == "update" and len(names) == 1 and (folder(top) / f"{names[0]}.txt").is_file():
        old = (folder(top) / f"{names[0]}.txt").read_text(encoding="utf-8").split("\n", 1)[0]
        print("updated " + store(top, names[0], old[len(HEAD):]).relative_to(top).as_posix())
        return 0
    print("usage: golden_snap.py add <name> -- <command> | check | update <name>")
    return 2


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
