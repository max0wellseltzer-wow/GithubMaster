"""dawn.verify: checks the file paths and commit shas named in the newest handoff, and reports the ones that are gone.

    SessionStart hook:  python -S -B .claude/hooks/dawn_verify.py --hook     startup|resume: "[gone] ..." or silence
    python dawn_verify.py --selftest

Card 274, bred from sleep.handoff x claims.tests (conjugation: the handoff hands its claims to the checker, which
returns the dead ones). A path is live when os.path.exists finds it in the checkout; a sha (7 to 40 hex digits, with
at least one digit and one letter) is live when `git cat-file -e` finds the object. Dead ones are listed, not
re-sent with the body: the session is told "[gone] path-or-sha" for each. Nothing is said when every reference is
live or the handoff has none. The handoff is the newest *.md in GHM_HANDOFF_DIR or docs/80-sessions/handoffs.
Cost every session: about 60 bytes at start when something is gone, nothing otherwise. Measured: not measured.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

PATH = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)+[\w.-]+|[\w-]+\.(?:py|md|json|ts|js|toml|yml|yaml|txt|sh|csv))(?![\w/])")
SHA = re.compile(r"(?<![\w.-])([0-9a-f]{7,40})(?![\w-]|\.\w)")


def latest_handoff(top: Path):
    named = os.environ.get("GHM_HANDOFF_DIR", "")
    folder = (Path(named) if Path(named).is_absolute() else top / named) if named else top / "docs/80-sessions/handoffs"
    files = sorted(folder.glob("*.md"), key=lambda p: p.stat().st_mtime) if folder.is_dir() else []
    return files[-1] if files else None


def sha_exists(top: Path, sha: str) -> bool:
    done = subprocess.run(["git", "cat-file", "-e", sha], cwd=str(top), capture_output=True)
    return done.returncode == 0


def gone_refs(top: Path, text: str) -> list:
    """The references in text that the checkout does not have, in the order they appear, each once."""
    dead = []
    for token in (t.rstrip(".") for t in PATH.findall(text)):
        if not (top / token).exists() and token not in dead:
            dead.append(token)
    for sha in SHA.findall(text):
        if re.search(r"\d", sha) and re.search(r"[a-f]", sha) and not sha_exists(top, sha) and sha not in dead:
            dead.append(sha)
    return dead


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart":
        return None
    top = kit.root(ev)
    path = latest_handoff(top)
    if path is None:
        return None
    dead = gone_refs(top, path.read_text(encoding="utf-8", errors="replace"))
    if not dead:
        return None
    return kit.context("SessionStart", "[gone] " + ", ".join(dead))


def selftest() -> int:
    os.environ.pop("GHM_HANDOFF_DIR", None)   # the machine's own folder is not the sandbox's
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # a throwaway repo takes no config of the machine
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(top)], check=False)
    subprocess.run(["git", "-C", str(top), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                    "--allow-empty", "-m", "first"], check=False)
    commit = subprocess.run(["git", "-C", str(top), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (top / "src").mkdir()
    (top / "src" / "exists.py").write_text("x = 1\n", encoding="utf-8")
    folder = top / "docs" / "80-sessions" / "handoffs"
    folder.mkdir(parents=True)
    handoff = folder / "2026-12-04_0000_handoff.md"
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    handoff.write_text(f"Work on src/exists.py at {commit[:9]}.\n", encoding="utf-8")
    bad += ["a live path and sha were reported gone"] * (reply(ev) is not None)
    handoff.write_text("Work on src/exists.py and old/gone.py, sha deadbeef1 and 3f2a9c1.\n", encoding="utf-8")
    got = reply(ev)
    said = got["hookSpecificOutput"]["additionalContext"] if got else ""
    bad += [f"gone refs were {said!r}"] * (said != "[gone] old/gone.py, deadbeef1, 3f2a9c1")
    bad += ["a live path was struck"] * ("src/exists.py" in said)
    return kit.report("dawn.verify", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
