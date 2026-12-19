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
sys.path[:0] = [str(HERE), str(HERE.parent / "watch.churn")]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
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
    bad += ["empty not said"] * ("no tracked" not in render({}))
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_age.py', 'hookkit.py', 'watch_churn.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in [] if "watch_age.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not [] and bool(wired))
    return kit.report("WATCH AGE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else print(render(ages(churn.cli()[0])))
