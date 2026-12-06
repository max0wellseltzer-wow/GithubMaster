"""handoff.hash: stamps each file a handoff names with a short hash, and lists the ones whose hash has since changed.

    python -S -B .claude/hooks/hash.py stamp HANDOFF.md [REPO]   adds ` sha:XXXXXXXX` after each `path`
    python -S -B .claude/hooks/hash.py check HANDOFF.md [REPO]   prints `changed: path` for each stamped file that differs
    python hash.py --selftest

A named file is a backticked path. The stamp is the first 8 hex digits of its SHA-1 over the exact bytes. A path with
no stamp is not checked. A stamped path that is now missing counts as changed. Stamping an unchanged file again writes
the same line. Card 254. Bred from handoff-link-census x restic (grafting, far: a backup tool names data by hash; a
handoff names files by path, which can change). Why: the file a handoff names may no longer be the file its writer saw.
Cost every session: 0 at start; one script run. Floor: flags every one of 20 edited files and none of 20 untouched.
Dies if: git log since the handoff gives the same list as cheaply. Measured: not measured.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

STAMPED = re.compile(r"`([\w./-]+\.\w+)`(?: sha:([0-9a-f]{8}))?")


def digest(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()[:8]


def stamp_text(text: str, base: Path) -> str:
    def mark(found):
        name = found.group(1)
        return f"`{name}` sha:{digest(base / name)}" if (base / name).is_file() else found.group(0)
    return STAMPED.sub(mark, text)


def changed_names(text: str, base: Path) -> list:
    out = []
    for found in STAMPED.finditer(text):
        name, old = found.group(1), found.group(2)
        if old and name not in out and (not (base / name).is_file() or digest(base / name) != old):
            out.append(name)
    return out


def selftest() -> int:
    import tempfile
    base, bad = Path(tempfile.mkdtemp()), []
    for name in ("edited.py", "same.py"):
        (base / name).write_text(f"{name} v1\n", encoding="utf-8")
    handoff = "Read `edited.py` and `same.py`, then continue."
    once = stamp_text(handoff, base)
    bad += ["an unchanged stamp is not stable"] * (stamp_text(once, base) != once)
    bad += ["nothing was stamped"] * ("sha:" not in once)
    bad += ["an untouched file was flagged right after stamping"] * (changed_names(once, base) != [])
    (base / "edited.py").write_text("edited.py v2\n", encoding="utf-8")
    bad += ["an edited file was not flagged"] * (changed_names(once, base) != ["edited.py"])
    (base / "edited.py").unlink()
    bad += ["a deleted stamped file was not flagged"] * ("edited.py" not in changed_names(once, base))
    bad += ["a line with no stamp was checked"] * (changed_names("Read `same.py` now.", base) != [])
    for item in bad:
        print("  " + item)
    print("handoff.hash FAILED" if bad else "handoff.hash OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 3 or sys.argv[1] not in ("stamp", "check"):
        sys.exit("usage: hash.py stamp|check HANDOFF.md [REPO] | --selftest")
    target, base = Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else Path.cwd()
    text = target.read_text(encoding="utf-8")
    if sys.argv[1] == "stamp":
        target.write_text(stamp_text(text, base), encoding="utf-8")
    else:
        for name in changed_names(text, base):
            print(f"changed: {name}")
