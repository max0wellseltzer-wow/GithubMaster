"""PostToolUse hook on Read: when a session reads a Python file, it is told once which tests cover that file.

    PostToolUse (Read):  python -S -B .claude/hooks/tests_near.py
    python tests_near.py --selftest

Quality 40, idea Q19 (workshop/bench/speed-waves.md, Max 2026-11-30): a change made with its tests in view keeps
them passing; a change made without them finds out late. A test here is a test_*.py or *_test.py file (tracked, or new and not ignored) that
imports the read file's module by name (`import x`, `import os, x`, `from x import`, `from .x import`,
`from a.x import`, `from . import x`, `from a import x`; a line in a docstring can match too), or a
file whose own name is test_<module>.py. At most MAX_SHOWN are named. Silent for a test file itself, for a file no
test covers, and for a file already shown this session (state: ghm-tests-near.json in the git folder, keyed by
session, the last SESSIONS kept). A file with no test is not recorded, so a test written later is named. No tokens unless a test is found; then one line.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

MAX_SHOWN = 5
STATE = "ghm-tests-near.json"
SESSIONS = 5        # sessions remembered at once: two sessions in one checkout each get their own list


def is_test(name: str) -> bool:
    return name.startswith("test_") or name.endswith("_test.py")


def test_texts(top: Path) -> list:
    """[(file, its text)] of every test file, tracked or new."""
    # Tracked and new (untracked, not ignored) files: a session's new test file is not committed yet. A live trial
    # (2026-11-30) wrote its tests to a new file; read tracked-only, deep.check called the logic untested.
    listed = kit.git(top, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "*.py").split("\0")
    found = []
    for rel in sorted(set(filter(None, listed))):
        if is_test(Path(rel).name):
            try:
                found.append((rel, (top / rel).read_text(encoding="utf-8", errors="replace")))
            except OSError:
                pass
    return found


def tests_of(top: Path, path: Path, texts: list | None = None) -> list:
    """The tracked test files that cover `path`, nearest first (fewest folders apart). `texts`: test_texts(top), given
    by a caller that asks about many files, so the tests are read once."""
    mod = path.parent.name if path.name == "__init__.py" else path.stem      # a package is imported by its folder's name
    uses = re.compile(rf"^\s*(?:import\s+[\w., ]*?\b(?:[\w.]+\.)?{mod}\b|from\s+[\w.]*\.?{mod}\s+import\b"
                      rf"|from\s+[\w.]+\s+import\s+[\w, ()]*\b{mod}\b)", re.M)
    found, here = [], path.resolve()
    for rel, text in test_texts(top) if texts is None else texts:
        name = Path(rel).name
        named = name in (f"test_{mod}.py", f"{mod}_test.py")
        # `mod in text` first: one substring look spares the pattern, and only a match pays for resolving paths
        if (named or mod in text and uses.search(text)) and (top / rel).resolve() != here:
            apart = len(set(Path(rel).parent.parts) ^ set(here.relative_to(top.resolve()).parent.parts))
            found.append((apart, rel))
    return [rel for _, rel in sorted(found)][:MAX_SHOWN]


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") != "Read":
        return None
    ask = ev.get("tool_input") or {}
    raw = str(ask.get("file_path") or "") if isinstance(ask, dict) else ""
    path = Path(raw)
    if path.suffix != ".py" or is_test(path.name) or not path.is_file():
        return None
    top = kit.root(ev)
    try:
        path.resolve().relative_to(top.resolve())
    except ValueError:
        return None
    seen = kit.load(top, STATE)
    session = str(ev.get("session_id") or "")
    shown = seen.get(session) if isinstance(seen.get(session), list) else []
    if str(path.resolve()) in shown:
        return None
    tests = tests_of(top, path)
    if not tests:
        return None     # not recorded: a test written later is still named at the next read
    seen = {k: v for k, v in seen.items() if isinstance(v, list)}
    seen[session] = shown + [str(path.resolve())]
    kit.save(top, STATE, dict(list(seen.items())[-SESSIONS:]))
    return kit.context("PostToolUse", f"[tests.near] Tests of {path.name}: {', '.join(tests)}. "
                                      "Run them after changing it.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    files = {"pkg/calc.py": "def add(a, b):\n    return a + b\n",
             "pkg/other.py": "X = 1\n",
             "tests/test_math.py": "from pkg.calc import add\n",
             "tests/test_calc.py": "import os\n",
             "tests/test_none.py": "import pkg.other\n",
             "notes/calc_notes.py": "from pkg.calc import add\n",
             "pkg/rel.py": "R = 1\n", "pkg/test_rel.py": "from . import rel\n",
             "pkg/multi.py": "M = 1\n", "tests/test_many.py": "import os, multi\n"}
    for rel, text in files.items():
        (top / rel).parent.mkdir(parents=True, exist_ok=True)
        (top / rel).write_text(text, encoding="utf-8")
        kit.git(top, "add", rel)
    ev = lambda rel, s="s1": {"tool_name": "Read", "cwd": str(top), "session_id": s,  # noqa: E731
                              "tool_input": {"file_path": str(top / rel)}}
    got = reply(ev("pkg/calc.py"))
    text = (got or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["calc's tests not named"] * (not ("tests/test_math.py" in text and "tests/test_calc.py" in text))
    bad += ["a non-test importer was named"] * ("calc_notes" in text)
    bad += ["a test of another module was named"] * ("test_none" in text)
    bad += ["shown twice in one session"] * (reply(ev("pkg/calc.py")) is not None)
    bad += ["not shown again in a new session"] * (reply(ev("pkg/calc.py", "s2")) is None)
    bad += ["a test file spoke"] * (reply(ev("tests/test_math.py")) is not None)
    bad += ["a file with no tests spoke"] * (reply(ev("notes/calc_notes.py")) is not None)
    bad += ["another tool spoke"] * (reply({**ev("pkg/other.py"), "tool_name": "Edit"}) is not None)
    other = reply(ev("pkg/other.py", "s3"))
    bad += ["other's test not named"] * ("test_none" not in str(other))
    bad += ["`from . import rel` missed"] * ("test_rel" not in str(reply(ev("pkg/rel.py", "s4"))))
    bad += ["`import os, multi` missed"] * ("test_many" not in str(reply(ev("pkg/multi.py", "s4"))))
    bad += ["session s1 forgot what it was shown after s2 read"] * (reply(ev("pkg/calc.py")) is not None)
    (top / "pkg/late.py").write_text("L = 1\n", encoding="utf-8")
    kit.git(top, "add", "pkg/late.py")
    bad += ["late.py spoke with no test"] * (reply(ev("pkg/late.py", "s5")) is not None)
    (top / "tests/test_late.py").write_text("from pkg import late\n", encoding="utf-8")
    kit.git(top, "add", "tests/test_late.py")
    bad += ["a test written later was not named"] * ("test_late" not in str(reply(ev("pkg/late.py", "s5"))))
    (top / "pkg/fresh.py").write_text("F = 1\n", encoding="utf-8")
    (top / "tests/test_fresh.py").write_text("from pkg import fresh\n", encoding="utf-8")   # neither is added to git
    bad += ["an uncommitted test file was not named"] * ("test_fresh" not in str(reply(ev("pkg/fresh.py", "s6"))))
    (top / "boxed").mkdir()
    (top / "boxed/__init__.py").write_text("B = 1\n", encoding="utf-8")
    (top / "tests/test_box.py").write_text("import boxed\n", encoding="utf-8")
    bad += ["a package's __init__.py had no tests"] * ("tests/test_box.py" not in tests_of(top, top / "boxed/__init__.py"))
    return kit.report("TESTS.NEAR", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
