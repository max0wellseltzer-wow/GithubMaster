"""nodes: turns softgap's lines into nodes, each with a test name and a refutation line, UNTESTED where none matches.

    softgap-output | python nodes.py [tests-dir]      one line per gap: `gap | test | falsifier`
    python nodes.py --selftest

Card 296 (test/lift; bred from lift.softgap x drill-gap-falsifier-queue, symbiogenesis: softgap finds the soft spots,
the child writes each as a node that names the test which would show it real). It asks: what exactly would show this
soft spot is real? Every non-empty stdin line gives exactly one node line. The test is the test function whose name
shares a word (of four letters or more) with the gap line, searched in test_*.py under tests-dir (default: tests/);
no match prints UNTESTED. The falsifier line says what to run and what must fail. It feeds card 283 by its output
alone. Run on demand; no hook, no network. Cost every session: 0 at start; a walk of the test files on demand.
Measured: not measured. The card's kill test (over half UNTESTED on a repo with good coverage is a fault) has not been run.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

WORD = re.compile(r"[A-Za-z]{4,}")
DEF = re.compile(r"^\s*(?:async\s+)?def\s+(test\w*)", re.M)


def test_index(tests: Path) -> dict:
    """{test function name: 'file::name'} for every test function under tests."""
    index: dict = {}
    for path in sorted(tests.rglob("test_*.py")):
        try:
            found = DEF.findall(path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        for name in found:
            index.setdefault(name, f"{path.as_posix()}::{name}")
    return index


def node_for(gap: str, index: dict) -> tuple:
    """(test, falsifier) for one gap line; test is 'UNTESTED' when no test name shares a word with it."""
    words = {w.lower() for w in WORD.findall(gap)}
    for name, where in sorted(index.items()):
        parts = {p for p in name.lower().split("_") if len(p) >= 4}
        if parts & words:
            return where, f"run {where}; it must fail while the gap is present"
    return "UNTESTED", "no test names this gap; write one that fails while it is present"


def nodes(lines: list, index: dict) -> list:
    rows = []
    for line in lines:
        gap = line.strip()
        if not gap:
            continue
        test, falsifier = node_for(gap, index)
        rows.append(f"{gap} | {test} | {falsifier}")
    return rows


def selftest() -> int:
    import tempfile
    top = Path(tempfile.mkdtemp(prefix="nodes-test-"))
    (top / "test_parse.py").write_text("def test_parse_empty():\n    assert True\n", encoding="utf-8")
    index = test_index(top)
    got = nodes(["parse gives nothing on empty input", "", "cache never expires"], index)
    bad = []
    bad += ["one node per gap line not kept"] * (len(got) != 2)
    bad += ["matching test not named"] * (not got or "test_parse.py::test_parse_empty" not in got[0])
    bad += ["unmatched gap not UNTESTED"] * (len(got) < 2 or "| UNTESTED |" not in got[1])
    bad += ["falsifier line missing"] * (not got or "must fail" not in got[0])
    print("LIFT.NODES " + ("FAILED" if bad else "OK"))
    for item in bad:
        print("  " + item)
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    tests = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("tests")
    for row in nodes(sys.stdin.read().splitlines(), test_index(tests)):
        print(row)
