"""triage.py --fails: which failures of a test log are new and which were known; and <file>: every number in a file.

    python triage.py --fails [--known scratch/known_fails.txt] [--flaky FILE] [--save] < pytest.log     failures split
                                                                novel vs known, each novel one seen flaky before marked
    python triage.py <file>           one row per number: line, column, number, the line's words
    python triage.py --selftest

Builds the core only: the extractor and the sheet. It starts no reader; the second reader is a session the owner
starts under the harness audit/corpus-triage-spark.md, handed this list. The extractor takes every digit run
(1,234  3.5  1e-6  50%  v2 ones included): none is skipped, and --selftest checks that every digit of a text lies
inside a listed number. The bins: checked (a test or a tool shows it), known (a cited source), failed (shown
wrong), uncheckable (nothing here can decide it), open (not sorted yet; the card names four, this fifth keeps the
unsorted visible). Exit 0; the last line says how many numbers on how many lines.
--fails is its main job: the novel-vs-known split of a pytest or unittest log's failing tests (--save records the novel ones as known; the
known file is the `node<TAB>label` table) from bins.five (folded 2026-12-18). Silent when the log has no failure.
A novel failure whose test file is in a command tests.flaky saw fail and then pass unchanged (its list, flaky.txt in the
git folder) is marked `flaky before`: look for what varies before changing code.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?|\.\d+")
BINS = ("checked", "known", "failed", "uncheckable", "open")


def claims(text: str) -> list[tuple[int, int, str, str]]:
    """(line, column, number, the line's text) for every number in the text, in order."""
    return [(n, m.start() + 1, m.group().rstrip(","), row.strip()[:100])
            for n, row in enumerate(text.splitlines(), 1) for m in NUM.finditer(row)]


def sheet(name: str, text: str) -> str:
    rows = claims(text)
    out = [f"# {name}: {len(rows)} numbers", "# Sort each into one bin: " + " | ".join(BINS)]
    out += [f"[open] {n}:{c}  {num}  | {words}" for n, c, num, words in rows]
    out.append(f"{len(rows)} numbers on {len({r[0] for r in rows})} lines")
    return "\n".join(out)


def red_nodes(log: str) -> list:
    """Node ids on `FAILED <node> - why` / `ERROR <node>` lines of a pytest log (a name may hold spaces) and the tests on
    `FAIL: test_x (mod.Case.test_x)` lines of unittest, each once, in order."""
    pytest = r"(?:FAILED|ERROR)\s+(\S+?\[.*?\](?= - |$)|\S.*?)(?: - .*)?$"
    found = re.finditer(rf"^(?:{pytest}|(?:FAIL|ERROR): (\w+) \(([\w.]+)\))", log, re.M)
    return list(dict.fromkeys(m[1] or (m[3] if m[3].endswith("." + m[2]) else f"{m[3]}.{m[2]}") for m in found
                              if not m[1] or "::" in m[1] or m[1].endswith(".py")))


def known_nodes(path: Path) -> set:
    """Nodes named in the known file (one `node<TAB>label` a line); a missing file is empty."""
    try:
        return {row.split("\t")[0] for row in path.read_text(encoding="utf-8").splitlines() if row.strip()}
    except OSError:
        return set()


def split(nodes: list, known: set) -> tuple:
    """(novel, known) failing nodes, each in log order."""
    return [n for n in nodes if n not in known], [n for n in nodes if n in known]


def flaky_list() -> Path:
    """Where tests.flaky keeps the commands it saw fail and then pass unchanged: flaky.txt in the git folder here."""
    done = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], capture_output=True, text=True)
    return Path(done.stdout.strip() or ".claude") / "flaky.txt"


def flaky_before(node: str, commands: list) -> bool:
    """One of the commands names this very test, or its whole file; a command that named another test of it does not count."""
    file = node.split("::")[0]
    return any(word == file or node == word or node.startswith((word + "::", word + "["))
               for command in commands for word in command.replace('"', " ").replace("'", " ").split())


def fails_report(log: str, path: Path, save: bool = False, commands: list = ()) -> str:
    """One counts line and up to five novel nodes, those seen flaky before marked; "" when the log has no failure.
    `save` records novel ones as known."""
    nodes = red_nodes(log)
    if not nodes:
        return ""
    fresh, old = split(nodes, known_nodes(path))
    out = [f"failures {len(nodes)}: novel {len(fresh)} known {len(old)}"] + [
        f"  novel: {n}" + ("  (flaky before: failed, then passed unchanged)" if flaky_before(n, commands) else "") for n in fresh[:5]]
    out += [f"  ... {len(fresh) - 5} more novel"] * (len(fresh) > 5)
    if save and fresh:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.writelines(f"{n}\tknown\n" for n in fresh)
    return "\n".join(out)


def selftest() -> int:
    text = "It took 1,234 ms (3.5%), 1e-6 s, v2 at 0.5; 12:30 on 2026-11-30.\n\nNothing here.\nx = 40\n"
    rows = claims(text)
    covered = set()
    spans = [(n, c - 1, c - 1 + len(num)) for n, c, num, _ in rows]
    for n, row in enumerate(text.splitlines(), 1):
        for i, ch in enumerate(row):
            if ch.isdigit() and not any(n == a and b <= i < e for a, b, e in spans):
                covered.add((n, i))
    bad = [f"digits not in a listed number: {sorted(covered)}"] * bool(covered)
    nums = [r[2] for r in rows]
    bad += [f"missed a number: {nums}"] * (not {"1,234", "3.5", "1e-6", "0.5", "40", "2026", "30"} <= set(nums))
    bad += ["listed a number on an empty line"] * any(r[0] in (2, 3) for r in rows)
    out = sheet("t", text)
    bad += ["sheet lacks its bins or its count line"] * ("uncheckable" not in out or f"{len(rows)} numbers on 2 lines" not in out)
    bad += ["a text with no number was not empty"] * bool(claims("no digits at all"))
    import tempfile
    log = "FAILED t/a.py::one - boom\nERROR t/b.py::two\nFAILED t/a.py::one - boom\nFAILED t/c.py::three\n3 failed\n"
    known_file = Path(tempfile.mkdtemp()) / "scratch" / "known_fails.txt"
    known_file.parent.mkdir()
    known_file.write_text("t/b.py::two\tknown\n", encoding="utf-8")
    fresh, old = split(red_nodes(log), known_nodes(known_file))
    bad += [f"novel/known split wrong: {fresh} {old}"] * (fresh != ["t/a.py::one", "t/c.py::three"] or old != ["t/b.py::two"])
    bad += ["silent case: no failures gave a split"] * (red_nodes("3 passed\n") != [])
    seen = ["pytest -q t/c.py", "pytest 't/a.py::two'"]           # t/c.py whole, and another test of t/a.py
    marked = [n for n in ("t/a.py::one", "t/a.py::two", "t/a.py::two[1]", "t/c.py::three", "t/cc.py::x") if flaky_before(n, seen)]
    bad += [f"seen flaky before: {marked}"] * (marked != ["t/a.py::two", "t/a.py::two[1]", "t/c.py::three"])
    told = fails_report(log, known_file, commands=seen)
    bad += [f"the report does not mark a flaky failure: {told!r}"] * ("t/c.py::three  (flaky before" not in told or "t/a.py::one  (" in told)
    first = fails_report(log, known_file, save=True)
    bad += [f"failure report wrong: {first!r}"] * ("failures 3: novel 2 known 1" not in first or "novel: t/a.py::one" not in first)
    bad += ["after save a failure was still novel"] * ("novel 0 known 3" not in fails_report(log, known_file))
    # 2026-12-24: a name was cut at a space, so a new failure of the same test read as known; unittest's lines were not read
    spaced = "FAILED t/a.py::t2[big mail] - assert 1\nFAILED t/a.py::t2[big bill]\nFAIL: test_z (t.C.test_z)\nERROR: test_y (t.C)\nERROR: no space left\nERROR could not connect\n"
    known_file.write_text("t/a.py::t2[big mail]\tknown\n", encoding="utf-8")
    fresh, old = split(red_nodes(spaced), known_nodes(known_file))
    bad += [f"names with a space or unittest's: {fresh} {old}"] * (
        fresh != ["t/a.py::t2[big bill]", "t.C.test_z", "t.C.test_y"] or old != ["t/a.py::t2[big mail]"])
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("triage FAILED" if bad else "triage OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--fails"]:
        arg = sys.argv[2:]
        known = Path(arg[arg.index("--known") + 1]) if "--known" in arg else Path("scratch/known_fails.txt")
        flaky = Path(arg[arg.index("--flaky") + 1]) if "--flaky" in arg else flaky_list()
        said = fails_report(sys.stdin.read(), known, "--save" in arg,
                            flaky.read_text(encoding="utf-8", errors="replace").splitlines() if flaky.is_file() else [])
        print(said) if said else None
        sys.exit(0)
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        sys.exit("usage: python triage.py <file>")
    print(sheet(sys.argv[1], Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")))
