"""rerun.pair: at Stop, reruns each test that failed in the last pytest run once, and labels it REAL or FLAKY.

    Stop hook:  python -S -B .claude/hooks/rerun_pair.py --hook
    python rerun_pair.py --selftest

Card 288 (checks/rerun; bred from tests.lastfail x lift.second, crossover: lastfail names a failure, second reruns it
once, the child tells flaky from real by one repeat). It asks: did that failure repeat? The failed node ids come from
pytest's own cache (.pytest_cache/v/cache/lastfailed). Each one is rerun once with pytest; a pass is FLAKY, a fail is
REAL. Flaky nodes are appended to flaky.txt in the git folder (never tracked). Silent when the cache is missing,
when nothing failed, or when the event says stop_hook_active. Prints a systemMessage only when a node failed.
Cost every session: one rerun per failed node at Stop; 0 when green. Measured: not measured. The card's kill test
(no more than 1 in 20 seeded real faults labelled FLAKY) has not been run.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

CACHE = Path(".pytest_cache") / "v" / "cache" / "lastfailed"
RUNNER = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]


def failed_nodes(top: Path) -> list:
    try:
        return sorted(json.loads((top / CACHE).read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return []


def rerun_one(top: Path, node: str, runner: list) -> str:
    """'FLAKY' when the node passes on its one repeat, 'REAL' when it fails again."""
    done = subprocess.run(runner + [node], cwd=str(top), capture_output=True, timeout=600)
    return "FLAKY" if done.returncode == 0 else "REAL"


def reply(ev: dict, runner: list = RUNNER) -> dict | None:
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active"):
        return None
    top = kit.root(ev)
    nodes = failed_nodes(top)
    if not nodes:
        return None
    labels = [f"{rerun_one(top, node, runner)} {node}" for node in nodes]
    flaky = [line[6:] for line in labels if line.startswith("FLAKY")]
    if flaky:
        with (kit.home(top) / "flaky.txt").open("a", encoding="utf-8") as out:
            out.write("".join(name + "\n" for name in flaky))
    return {"systemMessage": "[rerun.pair]\n" + "\n".join(labels)}


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "Stop", "cwd": str(top)}
    fake = [sys.executable, "-S", "-c", "import sys; sys.exit(1 if 'real' in sys.argv[-1] else 0)"]
    bad = []
    bad += ["spoke with no cache"] * (reply(ev, fake) is not None)
    cache = top / CACHE
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"t/test_a.py::flaky_one": True, "t/test_b.py::real_one": True}), encoding="utf-8")
    said = (reply(ev, fake) or {}).get("systemMessage", "")
    bad += ["flaky node not labelled FLAKY"] * ("FLAKY t/test_a.py::flaky_one" not in said)
    bad += ["real node not labelled REAL"] * ("REAL t/test_b.py::real_one" not in said)
    bad += ["flaky node not recorded"] * ("flaky_one" not in (kit.home(top) / "flaky.txt").read_text(encoding="utf-8"))
    bad += ["spoke when stop_hook_active"] * (reply({**ev, "stop_hook_active": True}, fake) is not None)
    cache.write_text("{}", encoding="utf-8")
    bad += ["spoke on a green run"] * (reply(ev, fake) is not None)
    return kit.report("RERUN.PAIR", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
