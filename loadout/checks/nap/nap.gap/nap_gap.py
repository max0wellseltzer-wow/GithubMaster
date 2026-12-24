"""nap.gap: how long the session sits idle between a finished turn and the next prompt.

    Stop hook:             python -S -B .claude/hooks/nap_gap.py --hook    stamps the time the turn ended
    UserPromptSubmit hook: python -S -B .claude/hooks/nap_gap.py --hook    appends one row to nap/gaps.csv
    python nap_gap.py --median      prints the median and the 20th percentile of the gaps, in seconds
    python nap_gap.py --selftest

Card 267, bred from keep-going-latency x sleep.runner (crossover). The 20th percentile is what a background job
may use: slice.py (card 268) fits its jobs to it. Silent on every event: the hook never answers the session.
Cost every session: 0 bytes at start; one cheap hook run on Stop and one on UserPromptSubmit. The rows live in
the git folder (never tracked): <git folder>/nap/gaps.csv, and the stamp in <git folder>/nap-stop.json.
Measured: not measured.
"""

from __future__ import annotations

import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STAMP = "nap-stop.json"


def rows(top) -> list:
    path = kit.home(top) / "nap" / "gaps.csv"
    try:
        return [float(x.split(",")[1]) for x in path.read_text(encoding="utf-8").splitlines() if "," in x]
    except (OSError, ValueError, IndexError):
        return []


def summary(gaps: list) -> tuple:
    """(median, 20th percentile) in seconds, or (None, None) with no gaps yet."""
    if not gaps:
        return None, None
    return statistics.median(gaps), statistics.quantiles(gaps, n=5)[0] if len(gaps) > 1 else gaps[0]


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "Stop":
        kit.save(top, STAMP, {"at": time.time()})
        return None
    if ev.get("hook_event_name") != "UserPromptSubmit":
        return None
    last = kit.load(top, STAMP, {})
    if not isinstance(last, dict) or not last.get("at"):
        return None
    kit.save(top, STAMP, {})                       # one gap per turn: a second prompt measures nothing
    path = kit.home(top) / "nap" / "gaps.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as out:
        out.write(f"{int(time.time())},{max(0.0, time.time() - float(last['at'])):.1f}\n")
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = []
    bad += ["spoke with no stamp"] * (reply(ev("UserPromptSubmit", prompt="hi")) is not None)
    bad += ["wrote a row with no stamp"] * (rows(top) != [])
    reply(ev("Stop"))
    reply(ev("UserPromptSubmit", prompt="next"))
    got = rows(top)
    bad += ["one turn gave no single gap"] * (len(got) != 1 or got[0] < 0)
    reply(ev("UserPromptSubmit", prompt="again"))
    bad += ["a second prompt counted again"] * (len(rows(top)) != 1)
    bad += ["summary of 2, 4, 6 is wrong"] * (summary([2.0, 4.0, 6.0])[0] != 4.0)
    return kit.report("nap.gap", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--median"]:
        print(*("%.1f" % x if x is not None else "none" for x in summary(rows(kit.root({})))))
        sys.exit(0)
    kit.run(reply)
