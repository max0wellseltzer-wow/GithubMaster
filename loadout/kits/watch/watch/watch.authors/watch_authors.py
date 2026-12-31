"""Who knows what: per top-level folder the author with most current lines and their share; one-author folders flagged.

    python .claude/hooks/watch_authors.py [repo]
    python watch_authors.py --selftest

Git blame on 40 tracked text files at most, the biggest of every folder first. A folder where one author holds more
than 80% is flagged "bus factor 1", unless the whole history has one author: then every folder would be. The biggest
folder is split one level further. A folder it did not reach is named, and so is a shallow clone.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "watch.churn")]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402
import watch_churn as churn  # noqa: E402

from collections import Counter  # noqa: E402

LIMIT = 0.8


def owners(top) -> dict:
    found = {}
    for rel in churn.spread(top)[0]:
        parts = rel.split("/")
        mine = Counter(who for who, _ in churn.blame(top, rel))
        found.setdefault(parts[0] if len(parts) > 1 else ".", Counter()).update(mine)
        if len(parts) > 2:
            found.setdefault(parts[0] + "/" + parts[1], Counter()).update(mine)
    return found


def line(name, tally) -> str:
    who, n = tally.most_common(1)[0]
    share = n / sum(tally.values())
    return f"  {name}: {who} {share:.0%} of {sum(tally.values())}" + ("  <- bus factor 1" if share > LIMIT else "")


def render(found) -> str:
    tops = {k: v for k, v in found.items() if "/" not in k}
    if not tops:
        return "[watch.authors] no tracked text files"
    big = max(tops, key=lambda k: sum(tops[k].values()))
    rows = [line(k, tops[k]) for k in sorted(tops, key=lambda k: -sum(tops[k].values()))[:12]]
    rows += [line(k, v) for k, v in sorted(found.items()) if k.startswith(big + "/")][:8]
    return "\n".join(["[watch.authors] top author per folder (sampled lines)"] + rows)


def report(top) -> str:
    text, out = render(owners(top)), churn.spread(top)[1]
    team = set(kit.git(top, "log", "--format=%an").splitlines())
    if len(team) == 1:
        text = text.replace("  <- bus factor 1", "") + "\n  one author in the whole history: the bus factor is 1 everywhere"
    return "\n".join([text] + [f"  not reached: {', '.join(out)}"] * bool(out) + [churn.shallow(top)] * bool(churn.shallow(top)))


def selftest() -> int:
    top = kit.sandbox()
    churn.put(top, "solo/a.py", "x\n" * 20, "solo", who="Alice")
    churn.put(top, "duo/b.py", "y\n" * 10, "duo1", who="Alice")
    churn.put(top, "duo/b.py", "y\n" * 10 + "z\n" * 10, "duo2", who="Bob")
    text = render(owners(top))
    solo = [r for r in text.splitlines() if r.startswith("  solo")]
    duo = [r for r in text.splitlines() if r.startswith("  duo")]
    bad = ["solo not flagged"] * (not solo or "bus factor 1" not in solo[0] or "Alice 100%" not in solo[0])
    bad += ["duo flagged"] * (not duo or "bus factor" in duo[0])
    churn.put(top, "docs/d.md", "d\n", "docs", who="Bob")
    for i in range(45):                            # one folder of big files must not push the small ones out
        churn.put(top, f"solo/n{i}.py", "y\n" * 50, "many", who="Alice")
    text = report(top)
    bad += [f"the small folder a second person wrote is missing: {text}"] * ("  docs: Bob 100% of 1  <- bus factor 1" not in text)
    alone = kit.sandbox()                          # its first commit's author is the only one
    churn.put(alone, "a/a.py", "x\n" * 9, "one")
    churn.put(alone, "b/b.py", "x\n" * 9, "two")
    text = report(alone)
    bad += [f"a repo with one author was told bus factors: {text}"] * ("<- bus" in text or "one author" not in text)
    bad += ["empty not said"] * ("no tracked" not in render({}))
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_authors.py', 'hookkit.py', 'watch_churn.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in [] if "watch_authors.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not [] and bool(wired))
    return kit.report("WATCH AUTHORS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else print(report(churn.cli()[0]))
