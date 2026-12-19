"""Check: an append-only file never lost a line. Exit 1 names each file and its first lost line.

    python -S -B .claude/hooks/append_check.py PATH...      run from the repo root by the gate
    python append_check.py --selftest

Every distinct line of the committed version (HEAD) must still be in the file on disk. New lines may go anywhere,
so a merge that keeps both sides passes, and so does removing an exact duplicate (GithubMaster's own history has
one: the merge of PR 94 dropped two repeated bench rows). An edited, dropped or overwritten line fails. A path that
is not in HEAD yet, or not on disk, is skipped. The law comes from assay (native.py, "never lost a line").
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402


def lost(before: str, after: str) -> list:
    """Distinct lines of `before` that `after` no longer holds, in `before`'s order."""
    kept = set(after.splitlines())
    return list(dict.fromkeys(line for line in before.splitlines() if line not in kept))


def main(argv: list) -> int:
    top, bad = Path.cwd(), []
    for name in argv:
        path = top / name
        before = kit.git(top, "show", f"HEAD:{name}") if path.is_file() else ""
        if not before:
            continue
        gone = lost(before, path.read_text(encoding="utf-8", errors="replace"))
        if gone:
            bad.append(f"{name}: {len(gone)} line(s) gone, first {gone[0][:80]!r}")
    if bad:
        print("logs.append: append-only file lost lines: " + "; ".join(bad) + " ... put them back, only add.")
    return 1 if bad else 0


def selftest() -> int:
    import os
    top, home, bad = kit.sandbox(), Path.cwd(), []
    log = top / "log.txt"
    log.write_text("a\nb\nb\nc\n", encoding="utf-8")
    kit.git(top, "add", "log.txt")
    kit.git(top, "commit", "-q", "-m", "log")
    bad += ["lost a dropped line"] * (lost("a\nb\n", "a\n") != ["b"])
    bad += ["lost an appended file"] * bool(lost("a\nb\n", "a\nb\nc\n"))
    bad += ["refused a both-sides merge"] * bool(lost("a\nb\n", "a\nx\nb\ny\n"))
    bad += ["refused a dropped duplicate"] * bool(lost("b\nb\n", "b\n"))
    os.chdir(top)
    try:
        bad += ["clean file flagged"] * (main(["log.txt", "new.txt"]) != 0)
        log.write_text("a\nc\nd\n", encoding="utf-8")
        import contextlib, io
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = main(["log.txt"])
        bad += ["lost line passed"] * (code != 1)
        bad += ["lost line not named"] * ("log.txt" not in said.getvalue() or "append-only file lost lines" not in said.getvalue())
        log.write_text("a\nb\nb\nC\n", encoding="utf-8")
        bad += ["edited line passed"] * (main(["log.txt"]) != 1)
        log.write_text("z\na\nb\nb\nc\n", encoding="utf-8")
        bad += ["added line refused"] * (main(["log.txt"]) != 0)
    finally:
        os.chdir(home)
    if (HERE / "install.py").is_file():     # the installer must leave the gate that runs this check
        import importlib.util
        spec = importlib.util.spec_from_file_location("inst", HERE / "install.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.install(top, ["log.txt"])
        bad += ["install left no gate"] * (not (top / ".claude" / "hooks" / "check_gate.py").is_file())
        bad += ["install left no check script"] * (not (top / ".claude" / "hooks" / Path(__file__).name).is_file())
    return kit.report("LOGS.APPEND", bad)


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
