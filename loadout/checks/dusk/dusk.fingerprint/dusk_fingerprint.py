"""dusk.fingerprint: records hashes of settings, hook files and CLAUDE.md at session end; names what changed at start.

Card 265, bred from sleep.index x precommit-bundle (grafting: the index is a hash table of memory; the gate half checks
only what changed; the child hashes settings and hook files).

    SessionEnd hook:    python -S -B .claude/hooks/dusk_fingerprint.py --hook    stores SHA-256 in scratch/dusk/fp.json
    SessionStart hook:  python -S -B .claude/hooks/dusk_fingerprint.py --hook    names the files whose hash differs
    python dusk_fingerprint.py --selftest

Hashed: .claude/settings.json, every file in .claude/hooks/, and CLAUDE.md. The store is in the git folder, never
tracked. With no stored record (a first session) the start stays silent. Stdlib only.
Cost every session: 0 when unchanged; a few hashes at each end.
Measured: not measured. Dies if git diff on the same files tells the session as cheaply.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STORE = "scratch/dusk/fp.json"


def watched_names(top: Path) -> list:
    names = [".claude/settings.json", "CLAUDE.md"]
    hooks = top / ".claude" / "hooks"
    if hooks.is_dir():
        names += [f".claude/hooks/{p.name}" for p in sorted(hooks.iterdir()) if p.is_file()]
    return names


def fingerprints(top: Path) -> dict:
    """name -> SHA-256 hex digest, for each watched file that exists."""
    return {name: hashlib.sha256((top / name).read_bytes()).hexdigest()
            for name in watched_names(top) if (top / name).is_file()}


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "SessionEnd":
        kit.save(top, STORE, fingerprints(top))
        return None
    stored = kit.load(top, STORE, None)
    if not stored:
        return None
    now = fingerprints(top)
    changed = sorted(n for n in set(stored) | set(now) if stored.get(n) != now.get(n))
    if not changed:
        return None
    return kit.context("SessionStart", "[dusk.fingerprint] changed while nobody watched: " + ", ".join(changed))


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = []
    (top / ".claude" / "hooks").mkdir(parents=True)
    (top / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")
    (top / ".claude" / "hooks" / "a.py").write_text("print(1)\n", encoding="utf-8")
    (top / "CLAUDE.md").write_text("# rules\n", encoding="utf-8")
    bad += ["spoke with no stored record"] * (reply(ev("SessionStart")) is not None)
    reply(ev("SessionEnd"))
    bad += ["spoke with nothing changed"] * (reply(ev("SessionStart")) is not None)
    (top / ".claude" / "hooks" / "a.py").write_text("print(2)\n", encoding="utf-8")
    said = reply(ev("SessionStart"))
    text = said["hookSpecificOutput"]["additionalContext"] if said else ""
    bad += ["one changed hook not named"] * (".claude/hooks/a.py" not in text)
    bad += ["an unchanged file was named"] * ("CLAUDE.md" in text)
    reply(ev("SessionEnd"))
    bad += ["spoke after the new record was stored"] * (reply(ev("SessionStart")) is not None)
    return kit.report("DUSK FINGERPRINT", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
