"""assay.slow: keeps the seconds each test takes, from pytest's --durations lines, so the slowest show first.

    PostToolUse (Bash) hook:  python -S -B .claude/hooks/assay_slow.py --hook     silent; merges the run's durations
    python assay_slow.py --selftest

Card 287 (test/assay; bred from tests.prefetch x cheapest-falsifier-first, symbiogenesis: prefetch warms the tests,
the child also records seconds per test, the data the cheap-first ordering needs). It asks: which tests cost the most
per run? A pytest call whose output carries '--durations' lines (`0.52s call  tests/x.py::test_y`) is read from the
tool result; the seconds of setup, call and teardown are summed per node and written over the node's last value.
The table is kept in the git folder (never tracked) and holds the slowest 200 nodes, so it stays small (under 20 KB).
Prints nothing, ever. Cost every session: 0 at start; one hook run per pytest call; 0 bytes out.
Measured: not measured. The card's kill test (the slowest three recorded are the slowest three of a fresh run) has not been run.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

FILE = "assay-durations.json"
KEEP = 200
LINE = re.compile(r"^\s*([\d.]+)s\s+(?:setup|call|teardown)\s+(\S+::\S+)", re.M)


def durations(text: str) -> dict:
    """Seconds per node for one run's --durations text: the three phases of a node are summed."""
    got: dict = {}
    for secs, node in LINE.findall(text or ""):
        got[node] = round(got.get(node, 0.0) + float(secs), 3)
    return got


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse" or "pytest" not in kit.command(ev):
        return None
    resp = ev.get("tool_response") or {}
    run = durations(str(resp.get("stdout") or "") + "\n" + str(resp.get("stderr") or "")
                    if isinstance(resp, dict) else "")
    if not run:
        return None
    top = kit.root(ev)
    table = kit.load(top, FILE, {})
    table.update(run)
    slowest = sorted(table.items(), key=lambda kv: (-kv[1], kv[0]))[:KEEP]
    kit.save(top, FILE, dict(slowest))
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda cmd, out, name="PostToolUse": {"hook_event_name": name, "cwd": str(top),
                                               "tool_name": "Bash", "tool_input": {"command": cmd},
                                               "tool_response": {"stdout": out, "stderr": ""}}
    bad = []
    text = "0.52s call     tests/test_a.py::test_one\n0.10s setup    tests/test_a.py::test_one\n1.50s call     tests/test_b.py::test_two\n"
    bad += ["durations not parsed"] * (durations(text) != {"tests/test_a.py::test_one": 0.62,
                                                          "tests/test_b.py::test_two": 1.5})
    reply(ev("pytest -q --durations=0", text))
    got = kit.load(top, FILE, {})
    bad += ["first run not kept"] * (got.get("tests/test_b.py::test_two") != 1.5)
    bad += ["silent case wrote state"] * (reply(ev("ls -la", text)) is not None
                                          or kit.load(top, FILE, {}) != got)
    bad += ["spoke on a pytest call"] * (reply(ev("pytest", text)) is not None)
    flood = "".join(f"{i + 1}.00s call     tests/t.py::test_{i}\n" for i in range(300))
    reply(ev("pytest --durations=0", flood))
    bad += ["table over 200 nodes"] * (len(kit.load(top, FILE, {})) > KEEP)
    return kit.report("ASSAY.SLOW", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
