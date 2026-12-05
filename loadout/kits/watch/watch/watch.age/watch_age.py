"""Code age: for each top-level folder the median and oldest age of its lines, youngest and oldest folders named.

    python .claude/hooks/watch_age.py [repo]
    python watch_age.py --selftest

Reads git blame on the 40 tracked text files with most lines, so the numbers are a sample, not the whole tree.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "watch.churn")] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402
import watch_churn as churn  # noqa: E402

from statistics import median  # noqa: E402


def ages(top) -> dict:
    now, found = time.time(), {}
    for rel in churn.sample(top):
        folder = rel.split("/")[0] if "/" in rel else "."
        found.setdefault(folder, []).extend((now - t) / 86400 for _, t in churn.blame(top, rel))
    return found


def render(found) -> str:
    rows = sorted((median(v), max(v), len(v), k) for k, v in found.items() if v)
    if not rows:
        return "[watch.age] no tracked text files"
    out = [f"[watch.age] youngest: {rows[0][3]} (median {rows[0][0]:.0f}d); oldest: {rows[-1][3]} (median {rows[-1][0]:.0f}d)",
           "  folder: median days / oldest days / lines (sampled)"]
    return "\n".join(out + [f"  {k}: {m:.0f} / {o:.0f} / {n}" for m, o, n, k in rows[:20]])


def selftest() -> int:
    top = kit.sandbox()
    churn.put(top, "old/a.py", "x\n" * 10, "old", date="2020-01-01T12:00:00")
    churn.put(top, "new/b.py", "y\n" * 10, "new")
    text = render(ages(top))
    bad = ["oldest folder wrong"] * ("oldest: old" not in text)
    bad += ["youngest folder wrong"] * ("youngest: old" in text)
    bad += ["old folder not years old"] * (ages(top)["old"][0] < 365 * 4)
    lines = text.splitlines()
    epoch = int(kit.git(top, "log", "-1", "--format=%at", "--", "old/a.py").strip())
    old_d = round((time.time() - epoch) / 86400)
    bad += ["old row not exact"] * (not any(l.startswith("  old: ") and l.split(": ")[1] == f"{old_d} / {old_d} / 10" for l in lines))
    bad += ["new row not exact"] * ("  new: 0 / 0 / 10" not in lines)
    bad += ["header wrong"] * ("  folder: median days / oldest days / lines (sampled)" not in lines
                              or not lines[0].endswith(f"; oldest: old (median {old_d}d)") or not lines[0].startswith("[watch.age] youngest: "))
    bad += ["age math wrong"] * (abs(ages(top)["old"][0] - (time.time() - epoch) / 86400) > 0.01)
    many = render({f"d{i:02d}": [float(i)] * 2 for i in range(25)})
    bad += ["rows not capped at 20"] * (len(many.splitlines()) != 22 or "d19:" not in many or "d20:" in many)
    bad += ["empty not said"] * ("no tracked" not in render({}))
    return kit.report("WATCH AGE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else print(render(ages(churn.cli()[0])))
