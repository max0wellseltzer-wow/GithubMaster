"""Stop hook: after a green run, reruns the changed test files with their node ids reversed and names the ones that
fail only reversed.

    Stop hook:  python -S -B .claude/hooks/assay_order.py --hook
    python assay_order.py --selftest

Why: a suite that passes in one order can hide tests that share state and only pass because an earlier one ran
first (card 286, conjugated from tests.autotest and five-bin-test-triage: autotest runs in one order; this runs the
changed tests in a second, reversed order). It acts only when the last run was green (no .pytest_cache lastfailed
entries) and the working tree has changed test_*.py files. It collects their node ids with pytest --collect-only,
reruns them reversed with `-p no:randomly` and `-p no:cacheprovider` (so nothing is cached), and blocks the Stop with
the failing node ids. Each run is capped at 20 s; a timeout stays silent. A session whose Stop follows a Stop hook
already running (stop_hook_active) is left alone, so it cannot loop.
Silent: no output when the suite passes both ways, when there is no changed test file, or when fewer than two nodes.
Cost every session: one extra pytest run at Stop, capped at 20 s; 0 bytes when the orders agree.
Measured: not measured.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

CAP_SECONDS = 20
PYTEST = [sys.executable, "-m", "pytest", "-p", "no:randomly", "-p", "no:cacheprovider"]


def changed_tests(top: Path) -> list:
    """Changed or new test_*.py files in the working tree, from git status."""
    files = []
    for line in kit.git(top, "status", "--porcelain").splitlines():
        path = line[3:].strip().strip('"')
        if Path(path).name.startswith("test_") and path.endswith(".py"):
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


def reversed_failures(top: Path, nodes: list) -> list | None:
    """Node ids that fail when run in reverse order; None when the run timed out."""
    try:
        done = subprocess.run(PYTEST + ["-q", "-rf", *reversed(nodes)], cwd=str(top), capture_output=True,
                              text=True, timeout=CAP_SECONDS)
    except subprocess.TimeoutExpired:
        return None
    return [line.split(" ")[1] for line in done.stdout.splitlines() if line.startswith("FAILED ")]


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
    nodes = node_ids(top, files)
    if len(nodes) < 2:
        return None
    failed = reversed_failures(top, nodes)
    if not failed:
        return None
    return kit.block("fails only when run in reverse order: " + ", ".join(failed))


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
    bad += ["a green last run was not judged"] * (reply(ev) is None)
    return kit.report("assay.order", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
