"""lift.reach: after an edit, runs only the test files that import the edited module, and reports the result.

    PostToolUse hook (Edit, Write):  python -S -B .claude/hooks/lift_reach.py --hook
    python lift_reach.py --selftest

Why: card 300, bred from tests.syntax x lift.changed (mediant). After one edit the question is "which tests can this
break?". The hook scans the checkout's test_*.py files with ast, keeps those that import the edited module by its name
(or is itself the edited test), and runs pytest on just those. It says "N test file(s) pass", or names the first
FAILED node. Silent when no test imports the edited module.
Cost every session: one ast scan of the test files per edit; one targeted pytest run when something imports it.
Measured: not measured.
Carries cheapest-first ordering from falsify.cheap (folded 2026-12-18): the targeted files run in the order of the seconds
scratch/durations.json records for them (unrecorded last), so the first FAILED node named is the cheapest; same cost.
Carries the parser of pytest --durations lines from assay.slow (folded 2026-12-18): when a targeted run's output holds
them, the seconds per node (setup+call+teardown summed) are merged into scratch/durations.json, the file the ordering
reads; with no such lines nothing is read or written, so the cost is unchanged.
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402


def importers(top: Path, module: str) -> list[Path]:
    """The test files under the checkout that import `module` (matched on its last dotted part)."""
    found = []
    for test in sorted(top.rglob("test_*.py")):
        if {".git", "__pycache__"} & set(test.parts):
            continue
        try:
            tree = ast.parse(test.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names += [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names += [node.module or ""] + [alias.name for alias in node.names]
        if any(name.split(".")[-1] == module for name in names if name):
            found.append(test)
    return found


def quickest_files(top: Path, files: list[Path]) -> list[Path]:
    """The files ordered by recorded seconds (scratch/durations.json, {"path::test": seconds}, summed a file); files with
    no recorded time keep their order after the timed ones. None is dropped."""
    try:
        seen = json.loads((top / "scratch" / "durations.json").read_text(encoding="utf-8"))
        seen = {k: float(v) for k, v in seen.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    except (OSError, ValueError, AttributeError):
        return list(files)
    total = {}
    for f in files:
        rel = f.relative_to(top).as_posix() + "::"
        hit = [v for k, v in seen.items() if k.startswith(rel)]
        if hit:
            total[f] = sum(hit)
    return sorted(files, key=lambda f: (f not in total, total.get(f, 0.0)))


DUR_LINE = re.compile(r"^\s*([\d.]+)s\s+(?:setup|call|teardown)\s+(\S+::\S+)", re.M)


def note_durations(top: Path, text: str) -> int:
    """Merge the --durations lines found in `text` into scratch/durations.json; returns how many nodes were noted."""
    fresh: dict = {}
    for secs, node in DUR_LINE.findall(text or ""):
        fresh[node] = round(fresh.get(node, 0.0) + float(secs), 3)
    if not fresh:
        return 0
    target = top / "scratch" / "durations.json"
    try:
        old = json.loads(target.read_text(encoding="utf-8"))
        old = old if isinstance(old, dict) else {}
    except (OSError, ValueError):
        old = {}
    old.update(fresh)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(old, indent=0, sort_keys=True), encoding="utf-8")
    except OSError:
        return 0
    return len(fresh)


def run_targets(top: Path, files: list[Path]) -> str:
    """One pytest run over the given files (cheapest first), reported in one line."""
    files = quickest_files(top, files)
    args = [sys.executable, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider"]
    try:
        quiet = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}   # no stale .pyc of an edited test
        got = subprocess.run(args + [str(f.relative_to(top)) for f in files], cwd=str(top), capture_output=True,
                             text=True, timeout=120, env=quiet)
    except subprocess.TimeoutExpired:
        return "lift.reach: the targeted run did not finish in 120 seconds"
    note_durations(top, got.stdout)
    if "No module named pytest" in got.stderr:
        return "lift.reach: pytest is not installed, so the targeted run did not happen"
    if got.returncode == 0:
        return f"lift.reach: {len(files)} test file(s) pass"
    failed = [line for line in got.stdout.splitlines() if line.startswith("FAILED")]
    return "lift.reach: " + (failed[0] if failed else f"pytest exited {got.returncode}")


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") not in ("Edit", "Write"):
        return None
    top = kit.root(ev)
    path = Path(str((ev.get("tool_input") or {}).get("file_path") or ""))
    if not path.is_absolute():
        path = top / path
    if path.suffix != ".py":
        return None
    targets = importers(top, path.stem)
    if path.name.startswith("test_"):
        targets = sorted(set(targets) | {path})
    if not targets:
        return None
    return kit.context("PostToolUse", run_targets(top, targets))


def selftest() -> int:
    top = kit.sandbox()

    def put(name: str, body: str) -> Path:
        target = top / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
        return target

    def edit(target: Path) -> dict | None:
        return reply({"hook_event_name": "PostToolUse", "tool_name": "Edit", "cwd": str(top),
                      "tool_input": {"file_path": str(target)}})

    module = put("lib/calc.py", "def add(a, b):\n    return a + b\n")
    put("tests/test_calc.py", "from lib.calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n")
    put("tests/test_other.py", "def test_unrelated():\n    assert False\n")
    bad = []
    got = str(edit(module))
    bad += ["the importing test did not pass or was not counted"] * ("1 test file(s) pass" not in got)
    bad += ["a test that does not import the module was run"] * ("unrelated" in got)
    put("tests/test_calc.py", "from lib.calc import add\n\ndef test_add():\n    assert add(1, 2) == 4\n")
    bad += ["a failing importer was not named"] * ("test_calc.py::test_add" not in str(edit(module)))
    put("lib/loose.py", "VALUE = 1\n")
    bad += ["ran tests for a module nothing imports"] * (edit(top / "lib/loose.py") is not None)
    import json
    put("scratch/durations.json", json.dumps({"tests/a.py::t1": 4.0, "tests/a.py::t2": 1.0, "tests/b.py::t1": 0.2, "tests/c.py::t1": "x"}))
    files = [top / "tests/a.py", top / "tests/unknown.py", top / "tests/b.py", top / "tests/c.py"]
    got = [f.name for f in quickest_files(top, files)]
    bad += [f"not cheapest first: {got}"] * (got != ["b.py", "a.py", "unknown.py", "c.py"])
    bad += ["a file was dropped"] * (len(got) != 4)
    bad += ["no durations file changed the order"] * ([f.name for f in quickest_files(top / "nowhere", files)] != [f.name for f in files])
    shutil_top = top / "dur"
    shutil_top.mkdir()
    note_durations(shutil_top, "0.50s call     tests/a.py::t1\n0.25s setup    tests/a.py::t1\n0.10s call tests/b.py::t2\nplain\n")
    saved = json.loads((shutil_top / "scratch/durations.json").read_text())
    bad += [f"durations not recorded or summed: {saved}"] * (saved != {"tests/a.py::t1": 0.75, "tests/b.py::t2": 0.1})
    note_durations(shutil_top, "2.00s call tests/a.py::t1\n")
    bad += ["a later run did not overwrite and keep the rest"] * (json.loads((shutil_top / "scratch/durations.json").read_text()) != {"tests/a.py::t1": 2.0, "tests/b.py::t2": 0.1})
    bad += ["wrote a file with no durations lines"] * (note_durations(top / "dur2", "1 passed in 0.1s") != 0 or (top / "dur2").exists())
    return kit.report("lift.reach", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
