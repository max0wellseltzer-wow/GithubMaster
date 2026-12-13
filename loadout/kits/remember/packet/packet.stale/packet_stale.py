"""packet.stale: which lines of the state packet no longer match the files they describe.

    SessionStart hook:   python -S -B .claude/hooks/packet_stale.py --hook        the stale lines of ghm-packet.md, silent if none
    by hand:             python -S -B .claude/hooks/packet_stale.py PACKET [REPO]  prints the stale lines of PACKET
    python packet_stale.py --selftest

A packet line that names a file in backticks and records `size N` or `mtime N` (epoch seconds) is compared with disk:
a missing file, another size or another mtime makes the line stale. Lines with no file or no record are never stale.
Card 247. Bred from corpus-state-feed-check x packet.parity (mediant): one compares a state feed with real files, the
other compares two packets. Why: a packet that describes a file it no longer matches sends the next session wrong.
Cost every session: 0 at start; one read of ghm-packet.md on SessionStart, silent unless a line is stale (under 300
bytes when it speaks). Floor: zero false stale on untouched files. Dies if: git diff since the packet date gives the
same set. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAMED = re.compile(r"`([^`\s]+)`")
SIZE = re.compile(r"\bsize (\d+)\b")
MTIME = re.compile(r"\bmtime (\d+)\b")


def stale_lines(packet: str, base: Path) -> list:
    found = []
    for line in packet.splitlines():
        named, size, mtime = NAMED.search(line), SIZE.search(line), MTIME.search(line)
        if not named or not (size or mtime):
            continue
        target = base / named.group(1)
        if not target.is_file():
            found.append(line)
            continue
        stat = target.stat()
        if (size and int(size.group(1)) != stat.st_size) or (mtime and int(mtime.group(1)) != int(stat.st_mtime)):
            found.append(line)
    return found


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    try:
        packet = (kit.home(top) / "ghm-packet.md").read_text(encoding="utf-8")
    except OSError:
        return None
    stale = stale_lines(packet, top)
    if not stale:
        return None
    return kit.context("SessionStart", "[packet.stale] these lines no longer match their files:\n" + "\n".join(stale[:10]))


def selftest() -> int:
    top = kit.sandbox()
    (top / "a.txt").write_text("hello\n", encoding="utf-8", newline="\n")
    mtime = int((top / "a.txt").stat().st_mtime)
    good = f"- `a.txt` size 6 mtime {mtime}"
    bad = []
    bad += ["an untouched file was called stale"] * bool(stale_lines(good, top))
    bad += ["a changed size was not caught"] * (not stale_lines(good.replace("size 6", "size 9"), top))
    bad += ["a missing file was not caught"] * (not stale_lines("- `gone.txt` size 3", top))
    bad += ["a line with no record was called stale"] * bool(stale_lines("- `a.txt` is the file", top))
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    (kit.home(top) / "ghm-packet.md").write_text(good, encoding="utf-8")
    bad += ["the hook spoke on a packet that matches"] * (reply(ev) is not None)
    (kit.home(top) / "ghm-packet.md").write_text(good.replace("size 6", "size 9"), encoding="utf-8")
    bad += ["the hook stayed silent on a stale packet"] * (reply(ev) is None)
    return kit.report("packet.stale", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--hook"]:
        kit.run(reply)
    if len(sys.argv) < 2:
        sys.exit("usage: packet_stale.py PACKET [REPO] | --hook | --selftest")
    base = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd()
    for line in stale_lines(Path(sys.argv[1]).read_text(encoding="utf-8"), base):
        print(line)
