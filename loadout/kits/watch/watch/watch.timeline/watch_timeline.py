"""Commit timeline: a sparkline of commits per day for the last 60 days, first and last commit, total, longest streak.

    python .claude/hooks/watch_timeline.py [repo]
    python watch_timeline.py --selftest

Streak = most consecutive calendar days with at least one commit, over the whole history.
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

from collections import Counter  # noqa: E402
from datetime import date, timedelta  # noqa: E402

BARS = "▁▂▃▄▅▆▇█"
SPAN = 60


def spark(per, today) -> str:
    days = [per.get((today - timedelta(d)).isoformat(), 0) for d in range(SPAN - 1, -1, -1)]
    top = max(days) or 1
    return "".join(BARS[max(1, round(n / top * 7)) if n else 0] for n in days)


def streak(per) -> int:
    best = run = 0
    for day in sorted(per):
        run = run + 1 if (date.fromisoformat(day) - timedelta(1)).isoformat() in per else 1
        best = max(best, run)
    return best


def render(top, today=None) -> str:
    per = Counter(c["iso"][:10] for c in churn.history(top))
    if not per:
        return "[watch.timeline] no commits"
    return "\n".join([f"[watch.timeline] commits per day, last {SPAN} days (oldest left)",
                      "  " + spark(per, today or date.today()),
                      f"  first {min(per)}  last {max(per)}  total {sum(per.values())}  longest streak {streak(per)} day(s)"])


def selftest() -> int:
    top = kit.sandbox()
    for i, when in enumerate(["2024-03-01T10:00:00", "2024-03-02T10:00:00", "2024-03-03T10:00:00", "2024-03-10T10:00:00",
                              "2024-03-10T11:00:00"]):
        churn.put(top, f"f{i}.txt", "x\n", f"c{i}", date=when)
    text = render(top, date(2024, 3, 12))
    bad = ["total wrong"] * ("total 6" not in text)
    bad += ["streak wrong"] * ("streak 3 day" not in text)
    bad += ["first/last wrong"] * ("first 2024-03-01" not in text or "last " not in text)
    bad += ["sparkline wrong"] * (len(text.splitlines()[1].strip()) != SPAN or "█" not in text)
    bad += ["empty not said"] * ("no commits" not in render(Path("/nonexistent-watch")))
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_timeline.py', 'hookkit.py', 'watch_churn.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in [] if "watch_timeline.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not [] and bool(wired))
    return kit.report("WATCH TIMELINE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else print(render(churn.cli()[0]))
