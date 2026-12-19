"""Names the hooks that failed in silence: hookkit.run swallows every error so a session goes on; this says which.

    SessionStart hook:  python -S -B .claude/hooks/watch_swallowed.py --hook
    python watch_swallowed.py [repo]        every logged error, newest last
    python watch_swallowed.py --selftest

Reads hookkit-errors.jsonl in the git folder (hookkit writes it, the newest 50 kept). At session start, errors
logged since the last start are counted per hook in one line; silent when there are none. The opposite of
hookkit's "never raises": nothing is raised, but nothing is hidden either.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

SEEN = "watch-swallowed.json"


def errors(top: Path) -> list:
    path = kit.home(top) / kit.ERRORS
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    rows, seen = errors(top), kit.load(top, SEEN).get("at", "")
    new = [r for r in rows if str(r.get("at", "")) > seen]
    if not new:
        return None
    kit.save(top, SEEN, {"at": max(str(r.get("at", "")) for r in new)})
    count = Counter(str(r.get("hook") or "?") for r in new)
    last = new[-1]
    names = ", ".join(f"{hook} x{n}" for hook, n in count.most_common(5))
    return kit.context("SessionStart", f"[watch.swallowed] {len(new)} hook error(s) were swallowed since the last "
                                       f"session: {names}. Newest: {last.get('hook')} {last.get('line')} "
                                       f"{last.get('error')}. All: python .claude/hooks/watch_swallowed.py")


def show(top: Path) -> str:
    rows = errors(top)
    return "\n".join(f"{r.get('at')}  {r.get('hook')}  {r.get('event')}  {r.get('line')}  {r.get('error')}"
                     for r in rows) or "No swallowed hook errors logged."


def selftest() -> int:
    top, bad = kit.sandbox(), []
    bad += ["spoke with no errors"] * (reply({"cwd": str(top)}) is not None)
    kit.swallowed({"cwd": str(top), "hook_event_name": "Stop"}, KeyError("x"))
    kit.swallowed({"cwd": str(top), "hook_event_name": "Stop"}, KeyError("y"))
    said = reply({"cwd": str(top)})
    text = str(said and said["hookSpecificOutput"]["additionalContext"])
    bad += [f"did not count two errors: {text}"] * ("2 hook error(s)" not in text or "KeyError" not in text)
    bad += ["spoke twice about the same errors"] * (reply({"cwd": str(top)}) is not None)
    bad += ["show lost an error"] * (show(top).count("KeyError") != 2)
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_swallowed.py', 'hookkit.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in ['SessionStart'] if "watch_swallowed.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not ['SessionStart'] and bool(wired))
    return kit.report("WATCH.SWALLOWED", bad)


if __name__ == "__main__":
    arg = sys.argv[1:2]
    if arg == ["--selftest"]:
        sys.exit(selftest())
    if arg == ["--hook"]:
        kit.run(reply)
    print(show(Path(arg[0]) if arg else kit.root({})))
