"""Commit rhythm: a 7 by 24 heat grid of when commits happen (weekday by hour, the committer's local time).

    python .claude/hooks/watch_rhythm.py [repo]
    python watch_rhythm.py --selftest

Darker is busier (. : - = + * # @). Names the busiest hour and the busiest day.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "watch.churn")]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402
import watch_churn as churn  # noqa: E402

from datetime import datetime  # noqa: E402

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
SHADE = " .:-=+*#@"


def grid(top) -> list:
    cells = [[0] * 24 for _ in DAYS]
    for c in churn.history(top):
        at = datetime.fromisoformat(c["iso"])
        cells[at.weekday()][at.hour] += 1
    return cells


def render(cells) -> str:
    top = max(max(r) for r in cells)
    if not top:
        return "[watch.rhythm] no commits"
    hours = [sum(r[h] for r in cells) for h in range(24)]
    days = [sum(r) for r in cells]
    out = ["[watch.rhythm] commits by weekday and hour", "      " + "".join(str(h % 10) for h in range(24))]
    out += [f"  {d} " + "".join(SHADE[-(-n * 8 // top)] for n in row) for d, row in zip(DAYS, cells)]
    return "\n".join(out + [f"busiest hour: {hours.index(max(hours)):02d}:00 ({max(hours)})   "
                            f"busiest day: {DAYS[days.index(max(days))]} ({max(days)})"])


def selftest() -> int:
    top = kit.sandbox()
    # The sandbox's own first commit is dated now: three commits at Monday 09:xx keep 09:00 and Monday the busiest
    # whenever the test runs (it failed on a Monday at 09:02 UTC, 2026-11-30, when "now" tied the hour).
    for i, when in enumerate(["2024-01-01T09:10:00", "2024-01-01T09:40:00", "2024-01-01T09:50:00",
                              "2024-01-02T14:00:00"]):
        churn.put(top, f"f{i}.txt", "x\n", f"c{i}", date=when)
    text = render(grid(top))
    bad = ["busiest hour wrong"] * ("busiest hour: 09:00 (" not in text)
    bad += ["busiest day wrong"] * ("busiest day: Mon" not in text)
    bad += ["grid not 7 rows"] * (len([r for r in text.splitlines() if r[2:5] in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")]) != 7)
    bad += ["empty not said"] * ("no commits" not in render([[0] * 24] * 7))
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_rhythm.py', 'hookkit.py', 'watch_churn.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in [] if "watch_rhythm.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not [] and bool(wired))
    return kit.report("WATCH RHYTHM", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else print(render(grid(churn.cli()[0])))
