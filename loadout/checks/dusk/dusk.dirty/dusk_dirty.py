"""dusk.dirty: names the files left uncommitted when a session ends; the next session reads one line about them.

Card 261, bred from sleep.handoff x precommit-bundle (crossover: the handoff says what was done, the gate half lists
exactly which files are dirty, so the child names unsaved work that neither names alone).

    SessionEnd hook:    python -S -B .claude/hooks/dusk_dirty.py --hook    writes scratch/dusk/dirty.txt: path, state, bytes
    SessionStart hook:  python -S -B .claude/hooks/dusk_dirty.py --hook    one line: the count and the three largest
    python dusk_dirty.py --selftest

The file lives in the git folder, never tracked. A clean tree writes an empty file and the start stays silent.
Carries the moved-head note from dusk.branch and the changed-file hashes (settings, hooks, CLAUDE.md) from
dusk.fingerprint (folded 2026-12-18): the end also saves head and hashes in scratch/dusk/moved.json; the start adds
"the repo moved ..." and "changed: ..." to its line, or speaks alone when they alone differ.
Cost every session: about 80 bytes at start (about 100 more when the repo moved); one git status and a few hashes at the end.
Measured: not measured. Dies if a fresh session finds the dirty files as fast with git status and the handoff alone.
"""

from __future__ import annotations

import hashlib
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SHOW = 3


def dirty_where(top: Path) -> Path:
    return kit.home(top) / "scratch" / "dusk" / "dirty.txt"


def dirty_rows(top: Path) -> list:
    """(path, state, bytes) for each line of git status --porcelain."""
    rows = []
    for line in kit.git(top, "status", "--porcelain").splitlines():
        if len(line) < 4:
            continue
        state, name = line[:2].strip() or "?", line[3:].strip().strip('"')
        path = top / name
        rows.append((name, state, os.path.getsize(path) if path.is_file() else 0))
    return rows


def watched(top: Path) -> dict:
    """sha256 of CLAUDE.md, .claude/settings.json and each .claude/hooks file."""
    names = [".claude/settings.json", "CLAUDE.md"] + [f".claude/hooks/{p.name}" for p in sorted((top / ".claude" / "hooks").glob("*"))]
    return {n: hashlib.sha256((top / n).read_bytes()).hexdigest() for n in names if (top / n).is_file()}


def moved_note(top: Path, saved: dict) -> list:
    """Lines for what moved since the last session end: the head, and the watched files whose hash differs."""
    out = []
    sha = kit.git(top, "rev-parse", "HEAD").strip()
    if saved.get("sha") and sha and sha != saved["sha"]:
        n = kit.git(top, "rev-list", "--count", f"{saved['sha']}..{sha}").strip() or "?"
        out.append(f"the repo moved ({saved.get('branch')} {saved['sha'][:8]} -> {sha[:8]}, {n} commit(s), "
                   f"saved {(time.time() - saved.get('time', time.time())) / 86400:.0f} day(s) ago)")
    was, now = saved.get("fp"), watched(top)
    if was is not None and (diff := sorted(k for k in set(was) | set(now) if was.get(k) != now.get(k))):
        out.append("changed: " + ", ".join(diff))
    return out


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    where = dirty_where(top)
    if ev.get("hook_event_name") == "SessionEnd":
        where.parent.mkdir(parents=True, exist_ok=True)
        where.write_text("".join(f"{n}\t{s}\t{b}\n" for n, s, b in dirty_rows(top)), encoding="utf-8")
        kit.save(top, "scratch/dusk/moved.json", {"sha": kit.git(top, "rev-parse", "HEAD").strip(),
                 "branch": kit.git(top, "rev-parse", "--abbrev-ref", "HEAD").strip(), "time": time.time(), "fp": watched(top)})
        return None
    try:
        rows = [line.split("\t") for line in where.read_text(encoding="utf-8").splitlines()]
    except OSError:
        return None
    rows = [(r[0], r[1], int(r[2])) for r in rows if len(r) == 3 and r[2].isdigit()]
    moved = moved_note(top, kit.load(top, "scratch/dusk/moved.json", {}) or {})
    if not rows and not moved:
        return None
    if not rows:
        return kit.context("SessionStart", "[dusk.dirty] " + "; ".join(moved))
    big = sorted(rows, key=lambda r: -r[2])[:SHOW]
    text = (f"[dusk.dirty] {len(rows)} file(s) left uncommitted last session; largest: "
            + ", ".join(f"{n} ({b} bytes)" for n, _, b in big))
    return kit.context("SessionStart", text + "".join("; " + m for m in moved))


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = []
    bad += ["spoke at a start with nothing saved"] * (reply(ev("SessionStart")) is not None)
    (top / "small.txt").write_text("x" * 4, encoding="utf-8")
    (top / "big.txt").write_text("y" * 900, encoding="utf-8")
    reply(ev("SessionEnd"))
    said = reply(ev("SessionStart"))
    text = said["hookSpecificOutput"]["additionalContext"] if said else ""
    bad += ["count of dirty files wrong"] * ("2 file(s)" not in text)
    bad += ["largest file not named first"] * ("big.txt (900 bytes)" not in text)
    kit.git(top, "commit", "--allow-empty", "-q", "-m", "moved")      # the head moves, a watched file appears
    (top / "CLAUDE.md").write_text("rules", encoding="utf-8")
    text = (reply(ev("SessionStart")) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["a moved head was not reported"] * ("repo moved" not in text or "1 commit(s)" not in text)
    bad += ["a changed CLAUDE.md was not named"] * ("changed: CLAUDE.md" not in text)
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "-m", "all")
    reply(ev("SessionEnd"))
    bad += ["spoke about a clean tree"] * (reply(ev("SessionStart")) is not None)
    return kit.report("DUSK DIRTY", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
