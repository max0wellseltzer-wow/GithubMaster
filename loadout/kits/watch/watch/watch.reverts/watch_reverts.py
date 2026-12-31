"""What was tried and backed out: commits that revert others, and changes a later commit undid exactly.

    python .claude/hooks/watch_reverts.py [repo]
    python watch_reverts.py --selftest

Looks at the last 200 commits. Lists commits whose subject starts with Revert or whose message says
"This reverts commit", and pairs where a later commit's diff of a file is the earlier one's with + and - swapped.
Blank lines and lines under SHORT characters are alike everywhere, so a pair of only such lines counts only when the
file went back to exactly what it was.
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


LAST = 200
SHOWN = 8
SHORT = 4


def inverse(top, found) -> list:
    """[(earlier, later, file)]: later's added/removed lines are exactly earlier's removed/added lines."""
    seen, pairs = {}, []
    for rec in reversed(kit.git(top, "log", f"-{LAST}", "-p", "--format=%x01%H", given=churn.HERE_ONLY).split("\x01")[1:]):
        sha, _, diff = rec.partition("\n")
        for part in diff.split("diff --git ")[1:]:
            rel = part.split("\n", 1)[0].rsplit(" b/", 1)[-1]
            rows = part.splitlines()
            add = sorted(r[1:] for r in rows if r[:1] == "+" and not r.startswith("+++"))
            gone = sorted(r[1:] for r in rows if r[:1] == "-" and not r.startswith("---"))
            if not add and not gone:
                continue
            blobs = next((r[6:].split()[0].split("..") for r in rows if r.startswith("index ")), ["", "?"])
            weak = all(len(r.strip()) < SHORT for r in add + gone)
            pairs += [(old, sha, rel) for old, a, g, was in seen.get(rel, []) if a == gone and g == add and (not weak or was == blobs[1])]
            seen.setdefault(rel, []).append((sha, add, gone, blobs[0]))
    return pairs


def render(top) -> str:
    found = churn.history(top, limit=LAST)
    by = {c["sha"]: c for c in found}
    named = [c for c in found if c["subject"].startswith("Revert") or "This reverts commit" in c["body"]]
    lines = [f"  {c['iso'][:10]} revert: {c['subject']}" for c in named]
    for old, new, rel in inverse(top, found):
        if old in by and new in by and by[new] not in named:
            lines.append(f"  {by[new]['iso'][:10]} undid {by[old]['iso'][:10]} on {rel}: {by[old]['subject']} -> {by[new]['subject']}")
    short = [churn.shallow(top)] * bool(churn.shallow(top))
    if not lines:
        return "\n".join([f"[watch.reverts] nothing backed out in the last {LAST} commits"] + short)
    more = [f"  ... and {len(lines) - SHOWN} more"] * (len(lines) > SHOWN)
    return "\n".join([f"[watch.reverts] {len(lines)} thing(s) tried and backed out"] + lines[:SHOWN] + more + short)


def selftest() -> int:
    top = kit.sandbox()
    bad = ["spoke on a clean history"] * ("nothing backed out" not in render(top))
    churn.put(top, "f.txt", "a\n", "add a")
    churn.put(top, "f.txt", "a\nb\n", "try b")
    churn.put(top, "f.txt", "a\n", "drop it again")
    churn.put(top, "g.txt", "g\n", 'Revert "add g"')
    text = render(top)
    bad += ["explicit revert missed"] * ('revert: Revert "add g"' not in text)
    bad += ["exact inverse missed"] * ("try b -> drop it again" not in text)
    bad += ["plain commit listed"] * ("add a ->" in text)
    # one blank line added here, another one taken out there: nothing was tried and backed out
    churn.put(top, "d.md", "one\ntwo\n\nthree\n", "docs")
    churn.put(top, "d.md", "one\n\ntwo\n\nthree\n", "air above two")
    churn.put(top, "d.md", "one\n\ntwo\nthree\n", "less air below")
    churn.put(top, "d.md", "one\n\ntwo\nthree\n}\n", "a bracket")
    text = render(top)
    bad += [f"blank lines moved about were called an undo: {text}"] * ("air above two" in text)
    churn.put(top, "d.md", "one\n\ntwo\nthree\n", "no bracket")
    bad += ["a short line taken back exactly was missed"] * ("a bracket -> no bracket" not in render(top))
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_reverts.py', 'hookkit.py', 'watch_churn.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in [] if "watch_reverts.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not [] and bool(wired))
    return kit.report("WATCH REVERTS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else print(render(churn.cli()[0]))
