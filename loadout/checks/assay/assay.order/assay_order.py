"""Stop hook: runs the changed test files in order and then with their node ids reversed, and names the tests that
pass in order and fail reversed.

    Stop hook:  python -S -B .claude/hooks/assay_order.py --hook
    python assay_order.py --selftest

Why: a suite that passes in one order can hide tests that share state and only pass because an earlier one ran
first (card 286, conjugated from tests.autotest and five-bin-test-triage: autotest runs in one order; this runs the
changed tests in a second, reversed order). It acts only when the last run was green (no .pytest_cache lastfailed
entries) and the working tree has changed or new test_*.py files. It collects their node ids with pytest
--collect-only, runs them in that order and then reversed with `-p no:randomly` and `-p no:cacheprovider` (so nothing
is cached), and blocks the Stop with the node ids that fail only reversed: a test that fails in order too is an
ordinary failure, not this hook's. Each run is capped at 20 s; a timeout stays silent. A session whose Stop follows a
Stop hook already running (stop_hook_active) is left alone, so it cannot loop.
Silent: when the suite passes both ways, when there is no changed test file, when fewer than two nodes, and for test
files it has judged before as they stand (assay-order.json in the git folder).
Cost every session: at a Stop after a test file changed, one collection and two pytest runs, 20 s each at most; 0
bytes when the orders agree.
Measured: not measured.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

CAP_SECONDS, STATE = 20, "assay-order.json"
PYTEST = [sys.executable, "-m", "pytest", "-p", "no:randomly", "-p", "no:cacheprovider"]


def changed_tests(top: Path) -> list:
    """Changed or new test_*.py files in the working tree, from git status."""
    files = []
    for line in kit.git(top, "status", "--porcelain", "-uall").splitlines():      # -uall: a new folder's files too
        path = line[3:].split(" -> ")[-1].strip().strip('"')
        if Path(path).name.startswith("test_") and path.endswith(".py") and (top / path).is_file():
            files.append(path)
    return files


def node_ids(top: Path, files: list) -> list:
    """The collected node ids (file::name), in pytest's collection order."""
    try:
        done = subprocess.run(PYTEST + ["--collect-only", "-q", *files], cwd=str(top), capture_output=True,
                              text=True, timeout=CAP_SECONDS)
    except subprocess.TimeoutExpired:
        return []
    return [line.strip() for line in done.stdout.splitlines() if "::" in line and " " not in line.strip()]


def failures(top: Path, nodes: list) -> list | None:
    """Node ids that fail when run in this order; None when the run timed out."""
    try:
        done = subprocess.run(PYTEST + ["-q", "-rfE", *nodes], cwd=str(top), capture_output=True,
                              text=True, timeout=CAP_SECONDS)
    except subprocess.TimeoutExpired:
        return None
    return [line.split(" ")[1] for line in done.stdout.splitlines() if line.startswith(("FAILED ", "ERROR "))]


def last_run_green(top: Path) -> bool:
    """True when the last pytest run left no failing node in its lastfailed cache (or left no cache at all)."""
    try:
        failed = json.loads((top / ".pytest_cache" / "v" / "cache" / "lastfailed").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    return not any(failed.values()) if isinstance(failed, dict) else True


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name", "Stop") != "Stop" or ev.get("stop_hook_active"):
        return None
    top = kit.root(ev)
    if not last_run_green(top):
        return None
    files = changed_tests(top)
    if not files:
        return None
    mark = hashlib.sha256(b"\0".join(f.encode() + (top / f).read_bytes() for f in sorted(files))).hexdigest()
    if kit.load(top, STATE).get("judged") == mark:
        return None
    kit.save(top, STATE, {"judged": mark})
    nodes = node_ids(top, files)
    if len(nodes) < 2:
        return None
    failed = failures(top, nodes[::-1])
    before = failures(top, nodes) if failed else None
    failed = [n for n in failed if n not in before] if failed and before is not None else []
    if not failed:
        return None
    return kit.block("fails only when run in reverse order: " + ", ".join(failed)
                     + ". An earlier test leaves something behind that they need: give each its own setup.")


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    (top / "test_order.py").write_text(
        "STATE = []\n\ndef test_first():\n    STATE.append(1)\n\ndef test_second():\n    assert STATE == [1]\n",
        encoding="utf-8")
    ev = {"hook_event_name": "Stop", "cwd": str(top)}
    got = reply(ev)
    bad += [f"reversed failure not named: {got}"] * ("test_second" not in str(got))
    bad += ["the Stop was not blocked with a reason"] * (not got or got.get("decision") != "block")
    bad += ["a stop_hook_active Stop ran again"] * (reply(dict(ev, stop_hook_active=True)) is not None)
    (top / "test_free.py").write_text("def test_alone():\n    assert 1 == 1\n\ndef test_also():\n    assert 2 == 2\n",
                                      encoding="utf-8")
    (top / "test_order.py").unlink()
    bad += ["an order-free suite was blocked"] * (reply(ev) is not None)
    (top / "test_red.py").write_text("def test_red():\n    assert False\n", encoding="utf-8")
    cache = top / ".pytest_cache" / "v" / "cache"
    cache.mkdir(parents=True)
    (cache / "lastfailed").write_text('{"test_red.py::test_red": true}', encoding="utf-8")
    bad += ["a red last run was re-judged"] * (reply(ev) is not None)
    (cache / "lastfailed").write_text("{}", encoding="utf-8")
    (top / "test_red.py").write_text("STATE = []\n\ndef test_x():\n    STATE.append(1)\n\ndef test_y():\n    assert STATE\n", encoding="utf-8")
    bad += ["a green last run was not judged"] * (reply(ev) is None)
    # 2026-12-24: a test that fails in any order was called an order fault, and a new folder's tests were never seen
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-qm", "t")
    (cache / "lastfailed").unlink()
    (top / "test_red.py").write_text("def test_red():\n    assert False\n\ndef test_ok():\n    pass\n", encoding="utf-8")
    bad += ["a test that fails in any order was called an order fault"] * (reply(ev) is not None)
    (top / "test_red.py").unlink()
    bad += ["spoke about a deleted test file"] * (reply(ev) is not None)
    (top / "fresh" / "tests").mkdir(parents=True)
    late = top / "fresh" / "tests" / "test_late.py"
    late.write_text("STATE = []\n\ndef test_one():\n    STATE.append(1)\n\ndef test_two():\n    assert STATE == [1]\n", encoding="utf-8")
    bad += ["an order fault in a new folder was missed"] * ("test_two" not in str(reply(ev)))
    bad += ["the same files were judged again"] * (reply(ev) is not None)
    late.write_text(late.read_text(encoding="utf-8") + "\ndef test_three():\n    pass\n", encoding="utf-8")
    bad += ["changed files were not judged again"] * (reply(ev) is None)
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-qm", "u")
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "lastfailed").write_text('{"test_other.py::test_red": true}', encoding="utf-8")
    later = top / "test_later.py"
    later.write_text("STATE = []\n\ndef test_a():\n    STATE.append(1)\n\ndef test_b():\n    assert STATE\n", encoding="utf-8")
    bad += ["an order fault was judged while the last run was red"] * (reply(ev) is not None)
    (cache / "lastfailed").unlink()
    global failures                                  # an in-order run that timed out: nothing to compare with
    real = failures
    failures = lambda _top, nodes: ["test_later.py::test_b"] if nodes[0].endswith("test_b") else None      # noqa: E731
    later.write_text(later.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    try:
        bad += ["spoke though the in-order run timed out"] * (reply(ev) is not None)
    finally:
        failures = real
    later.unlink()
    # one test has no other order: run twice anyway, this one (red the first time only) would be called an order fault
    (top / "test_lone.py").write_text("from pathlib import Path\n\ndef test_once():\n    mark = Path('ran.mark')\n"
                                      "    seen = mark.exists()\n    mark.write_text('x')\n    assert seen\n", encoding="utf-8")
    bad += ["a lone test was judged for its order"] * (reply(ev) is not None)
    return kit.report("assay.order", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
