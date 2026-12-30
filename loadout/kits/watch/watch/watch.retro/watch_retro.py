"""Weekly retro: commits, most touched files, biggest commit, reverts, unmerged branches, re-edited files, new TODO lines.

    python .claude/hooks/watch_retro.py [repo] [--days 7]
    python watch_retro.py --selftest

Needs watch_churn.py and watch_todos.py beside it (the installer copies them).
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "watch.churn"), str(HERE.parent / "watch.todos")]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402
import watch_churn as churn  # noqa: E402

from collections import Counter  # noqa: E402
import watch_todos  # noqa: E402


def render(top, days) -> str:
    found = churn.history(top, days)
    if not found:
        return f"[watch.retro] no commits in the last {days} days"
    files = Counter(f for c in found for f in c["files"]).most_common(5)
    sizes, sha = Counter(), ""
    for row in kit.git(top, "log", f"--since={days}.days", "--numstat", "--format=%x01%h %s", given=churn.HERE_ONLY).splitlines():
        if row.startswith("\x01"):
            sha = row[1:]
        elif row.count("\t") == 2 and row.split("\t")[0].isdigit():
            sizes[sha] += int(row.split("\t")[0]) + int(row.split("\t")[1])
    big = sizes.most_common(1)
    cur = kit.git(top, "rev-parse", "--abbrev-ref", "HEAD").strip()
    side = [f"{b} (+{n})" for b in kit.git(top, "for-each-ref", "refs/heads", "--format=%(refname:short)").split()
            if b != cur and (n := kit.git(top, "rev-list", "--count", f"HEAD..{b}").strip()) not in ("", "0")]
    todo = watch_todos.added(top, f"--since={days}.days")
    reverts = [c for c in found if c["subject"].startswith("Revert") or "This reverts commit" in c["body"]]
    out = [f"[watch.retro] last {days} days: {len(found)} commit(s), {len(reverts)} revert(s)",
           "  most touched: " + ", ".join(f"{f} x{n}" for f, n in files),
           "  biggest commit: " + (f"{big[0][0]} ({big[0][1]} lines changed)" if big else "not known here"),
           "  branches with commits not on " + f"{cur}: " + (", ".join(side) or "none"),
           "  re-edited, likely next to change: " + (", ".join(f"{f} x{n}" for n, f in churn.reedited(top)[:5]) or "none"),
           f"  new TODO lines, still there: {len(todo)}"]
    return "\n".join(out + [churn.shallow(top)] * bool(churn.shallow(top)) + [f"    {rel} ({s}): {text[:80]}" for s, rel, text in todo[:5]])


def selftest() -> int:
    top = kit.sandbox()
    churn.put(top, "a.py", "x = 1  # TODO later\n", "add a")
    churn.put(top, "b.py", "y\n" * 30, "add b")
    churn.put(top, "b.py", "y\n" * 31, 'Revert "oops"')
    kit.git(top, "checkout", "-q", "-b", "side")
    churn.put(top, "c.py", "z\n", "side work")
    kit.git(top, "checkout", "-q", "-")
    text = render(top, 7)
    bad = ["commit count wrong"] * ("4 commit(s), 1 revert(s)" not in text)
    bad += ["biggest commit wrong"] * ("biggest commit: " not in text or "30 lines" not in text)
    bad += ["side branch missed"] * ("side (+1)" not in text)
    bad += ["TODO missed"] * ("new TODO lines, still there: 1" not in text or "a.py" not in text)
    bad += ["most touched wrong"] * ("b.py x2" not in text)
    bad += ["re-edited line wrong"] * ("likely next to change: b.py x2\n" not in text)
    deep = kit.sandbox()
    kit.git(deep, "fetch", "-q", "--depth", "1", top.as_uri(), "HEAD")
    kit.git(deep, "checkout", "-q", "FETCH_HEAD")
    bad += ["a shallow history was not said"] * ("shallow clone" not in render(deep, 7))
    bad += ["empty window not said"] * ("no commits" not in render(Path("/nonexistent-watch"), 7))
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_retro.py', 'hookkit.py', 'watch_churn.py', 'watch_todos.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in [] if "watch_retro.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not [] and bool(wired))
    return kit.report("WATCH RETRO", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else print(render(*churn.cli(7)))
