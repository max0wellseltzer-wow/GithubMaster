"""What changed in this checkout since its last session ended: the commits, who made them, the files they touched.

    Stop hook:          python -S -B .claude/hooks/watch_since.py        remembers HEAD as the session ends
    SessionStart hook:  python -S -B .claude/hooks/watch_since.py        names what arrived since then, once
    python watch_since.py --selftest

A session that starts after a pull, a merge or another session's commits reads stale ideas of the code unless
someone tells it. Silent when nothing changed or no session ended here before. The mark is kept in the
checkout's git folder (watch-since.json), so each worktree has its own and nothing is tracked.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "watch-since.json"
SHOWN = 8          # commits named at most; the rest are counted


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    head = kit.git(top, "rev-parse", "HEAD").strip()
    if not head:
        return None
    if ev.get("hook_event_name") == "Stop":
        kit.save(top, STATE, {"head": head})
        return None
    last = kit.load(top, STATE).get("head")
    if not last or last == head or not kit.git(top, "rev-parse", "--verify", "-q", last + "^{commit}").strip():
        return None
    commits = kit.git(top, "log", "--format=%h %an: %s", f"{last}..{head}").splitlines()
    files = kit.git(top, "diff", "--name-only", last, head).splitlines()
    if not commits:
        return None
    lines = [f"[watch.since] {len(commits)} commit(s) arrived since the last session here, touching "
             f"{len(files)} file(s). Re-read before trusting what you remember of them:"]
    lines += ["  " + c for c in commits[:SHOWN]] + [f"  ... and {len(commits) - SHOWN} more"] * (len(commits) > SHOWN)
    lines += ["  files: " + ", ".join(files[:12]) + (" ..." if len(files) > 12 else "")]
    kit.save(top, STATE, {"head": head})
    return kit.context("SessionStart", "\n".join(lines))


def selftest() -> int:
    top = kit.sandbox()
    bad = ["spoke with no mark"] * (reply({"hook_event_name": "SessionStart", "cwd": str(top)}) is not None)
    reply({"hook_event_name": "Stop", "cwd": str(top)})
    bad += ["spoke when nothing changed"] * (reply({"hook_event_name": "SessionStart", "cwd": str(top)}) is not None)
    (top / "a.py").write_text("x = 1\n", encoding="utf-8")
    kit.git(top, "add", "a.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "add a")
    said = reply({"hook_event_name": "SessionStart", "cwd": str(top)})
    text = (said or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["did not name the new commit"] * ("add a" not in text or "a.py" not in text)
    bad += ["told twice"] * (reply({"hook_event_name": "SessionStart", "cwd": str(top)}) is not None)
    return kit.report("WATCH SINCE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
