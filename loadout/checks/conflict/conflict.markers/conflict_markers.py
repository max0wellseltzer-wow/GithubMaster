"""Check: no git-tracked text file holds a merge-conflict marker. Exit 1 names each file:line, or says that git gave no list.

    python -S -B .claude/hooks/conflict_markers.py [folder]      run from the repo root by the gate
    python conflict_markers.py --selftest

A marker is the three-line shape at the start of a line: a line of seven "<", a line of seven "=" alone, a
line of seven ">" later on. A line that merely looks like one (a heading underline, a lone "=======") is not
flagged. Binary files (a NUL in the first 8 KB) are skipped. The file:line named is the opening line.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

OPEN, MID, CLOSE = "<" * 7, "=" * 7, ">" * 7


def markers(text: str) -> list:
    """Line numbers where a complete open/mid/close conflict starts."""
    found, start, seen = [], 0, False
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith(OPEN + " ") or line == OPEN:
            start, seen = n, False
        elif start and line == MID:
            seen = True
        elif start and seen and (line.startswith(CLOSE + " ") or line == CLOSE):
            found.append(start)
            start = 0
    return found


def main(argv: list) -> int:
    top, hits = Path(argv[0] if argv else ".").resolve(), []
    if kit.git(top, "rev-parse", "--is-inside-work-tree").strip() != "true":      # git answers nothing: a pass would say a look was taken
        print(f"conflict.markers: git lists no files in {top}, so nothing was checked.")
        return 1
    for name in kit.git(top, "ls-files", "-z").split("\0"):
        try:
            data = (top / name).read_bytes() if name else b""
        except OSError:
            continue
        if data and b"\0" not in data[:8000]:
            hits += [f"{name}:{n}" for n in markers(data.decode("utf-8", "replace"))]
    if hits:
        print("conflict.markers: merge-conflict markers left in: " + ", ".join(hits[:20]) + " ... resolve them, then save.")
    return 1 if hits else 0


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    bad += ["clean repo flagged"] * (main([str(top)]) != 0)
    conflict = f"a\n{OPEN} HEAD\nx\n{MID}\ny\n{CLOSE} other\nb\n"
    (top / "c.txt").write_text(conflict, encoding="utf-8")
    (top / "lone.txt").write_text(f"title\n{MID}\nbody\n", encoding="utf-8")
    (top / "bin.dat").write_bytes(b"\0" + conflict.encode())
    (top / "ind.txt").write_text("  " + OPEN + " x\n" + MID + "\n" + CLOSE + "\n", encoding="utf-8")
    kit.git(top, "add", ".")
    bad += ["missed the marker"] * (markers(conflict) != [2])
    bad += ["flagged a lone ======="] * bool(markers(f"t\n{MID}\nb\n"))
    bad += ["flagged an indented marker"] * bool(markers("  " + OPEN + " x\n" + MID + "\n" + CLOSE + "\n"))
    lit = "a\n" + "<<<<<<<" + " HEAD\nx\n" + "=======" + "\ny\n" + ">>>>>>>" + " o\n"      # spelled out: the constants must be seven
    bad += ["seven-character marker missed"] * (markers(lit) != [2])
    bad += ["a close before the middle was flagged"] * bool(markers(f"{OPEN}\nx\n{CLOSE}\n"))
    edge = top / "edge.txt"
    edge.write_text(conflict + "x" * (8000 - len(conflict)) + "\0", encoding="utf-8")      # a NUL after byte 8000 is still text
    kit.git(top, "add", "edge.txt")
    kit.git(top, "rm", "-q", "--cached", "c.txt")
    bad += ["a NUL past the first 8000 bytes hid a marker"] * (main([str(top)]) != 1)
    kit.git(top, "rm", "-q", "--cached", "edge.txt")
    kit.git(top, "add", "c.txt")
    bad += ["tracked conflict passed"] * (main([str(top)]) != 1)
    kit.git(top, "rm", "-q", "--cached", "c.txt")
    bad += ["binary or lone line flagged"] * (main([str(top)]) != 0)
    cases = HERE / "test_conflict_markers.py"
    if cases.is_file():         # in GithubMaster only: the gate runs selftests, not test files, so this one brings its cases along
        done = kit.subprocess.run([sys.executable, "-B", str(cases)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        bad += [(done.stdout + done.stderr).strip()] * (done.returncode != 0)
    bad += ["a folder git knows nothing of passed"] * (main([str(top / "nowhere")]) != 1)
    if (HERE / "install.py").is_file():     # the installer must leave the gate that runs this check
        import importlib.util
        spec = importlib.util.spec_from_file_location("inst", HERE / "install.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.install(top)
        bad += ["install left no gate"] * (not (top / ".claude" / "hooks" / "check_gate.py").is_file())
        bad += ["install left no check script"] * (not (top / ".claude" / "hooks" / Path(__file__).name).is_file())
    return kit.report("CONFLICT.MARKERS", bad)


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
