"""cache.paths: Finds text in start files that only this machine has: a home path, a user name, a host name, a /tmp name.

    python -S -B .claude/hooks/paths.py FILE...      one row per line and kind: `FILE:LINE kind: text`; exit 0 when none
    python paths.py --selftest

Why: card 155 (bred from `cache.lint` x `secrets.write`, conjugation): lint finds a change; this child finds text tied to one
machine that makes the prompt prefix differ across machines, so the same repo is a cache miss on each. Read only: it opens
the named files, writes nothing, and never calls the network. A user name shorter than 3 letters is not searched for, since
it would match everywhere. Compare the output on three machines; a line that appears on one only is the finding.
Cost every session: 0 at start (it is a command, not a hook). Stdlib only. Measured: not measured.
"""

import getpass
import os
import re
import socket
import sys
import tempfile
from pathlib import Path


def kinds() -> list:
    """(kind, pattern) pairs for this machine's home path, user name, host name and /tmp names."""
    home = str(Path.home())
    found = [("home path", re.escape(home))]
    user = os.environ.get("USER") or getpass.getuser() or ""
    if len(user) >= 3:
        found.append(("user name", rf"\b{re.escape(user)}\b"))
    host = socket.gethostname().split(".")[0]
    if len(host) >= 3:
        found.append(("host name", rf"\b{re.escape(host)}\b"))
    found.append(("tmp path", r"/tmp/[\w.\-]+"))
    return found


def scan(path: Path) -> list:
    """(line number, kind, text) for every line of path that a kind matches."""
    rows = []
    text = path.read_text(encoding="utf-8", errors="replace")
    for number, line in enumerate(text.splitlines(), 1):
        for kind, pattern in kinds():
            if re.search(pattern, line):
                rows.append((number, kind, line.strip()))
    return rows


def main(files: list) -> int:
    hits = 0
    for name in files:
        path = Path(name)
        if not path.is_file():
            print(f"REFUSED: {name} is not a file")
            return 2
        for number, kind, text in scan(path):
            print(f"{name}:{number} {kind}: {text[:120]}")
            hits += 1
    print(f"{hits} machine-bound line(s)")
    return 0 if hits == 0 else 1


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        clean = Path(tmp) / "clean.md"
        clean.write_text("Use the tests before a claim.\nKeep answers short.\n", encoding="utf-8")
        bad += ["a clean file had hits"] * (scan(clean) != [])
        mixed = Path(tmp) / "mixed.md"
        mixed.write_text(f"Cache at {Path.home()}/x\nWrite to /tmp/build-out.txt\nNothing here.\n", encoding="utf-8")
        found = scan(mixed)
        bad += [f"home path on line 1 not found: {found}"] * ((1, "home path") not in [(n, k) for n, k, _ in found])
        bad += [f"/tmp name on line 2 not found: {found}"] * ((2, "tmp path") not in [(n, k) for n, k, _ in found])
        bad += ["a clean line was reported"] * any(n == 3 for n, _, _ in found)
    bad += ["a missing file was not refused"] * (main([str(Path(tempfile.gettempdir()) / "no-such-file.md")]) != 2)
    for item in bad:
        print("  " + item)
    print("cache.paths FAILED" if bad else "cache.paths OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit("usage: paths.py FILE...")
    sys.exit(main(sys.argv[1:]))
