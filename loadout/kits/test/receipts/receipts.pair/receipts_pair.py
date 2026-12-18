"""receipts.pair: Checks that every receipt in a packet has a second artifact behind it, and names the lone stems.

    python -S -B .claude/hooks/receipts_pair.py PACKET_DIR      prints each stem with fewer than two artifacts; writes nothing
    python receipts_pair.py --selftest

A receipt is a stem: the file name up to its first dot, so `login.build.log` and `login.test.txt` are two artifacts of
the stem `login`. Subfolders are not receipts and are not read. Only names are read, never contents.
Why: card 103 (bred from `receipts-need-a-ledger` x `packet.receipts`, heterosis): a receipt with one artifact backs
nothing a reviewer can check against a second. One parent finds stems with one artifact only; the other builds the
receipts; this child checks the packet before it is sent.
Cost every session: 0 at start; one run a packet, and it reads the names of one folder. Stdlib only.
Measured: not measured (it changes no session).
"""

import sys
import tempfile
from pathlib import Path


def stems(folder: Path) -> dict:
    """Stem -> file names of the files directly in folder, sorted."""
    found = {}
    for item in sorted(folder.iterdir()):
        if item.is_file():
            found.setdefault(item.name.split(".")[0], []).append(item.name)
    return found


def lone(folder: Path) -> list:
    """(stem, names) for each stem with fewer than two artifacts."""
    return [(stem, names) for stem, names in stems(folder).items() if len(names) < 2]


def main(folder: Path) -> int:
    if not folder.is_dir():
        print(f"REFUSED: {folder} is not a folder")
        return 2
    rows = lone(folder)
    for stem, names in rows:
        print(f"lone stem {stem}: {', '.join(names)}")
    print(f"{len(rows)} lone of {len(stems(folder))} stems")
    return 0


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name in ["login.build.log", "login.test.txt", "api.log", "api.md", "deploy.log", "x.lock"]:
            (folder / name).write_text("r", encoding="utf-8")
        (folder / "sub.d").mkdir()
        before = sorted(p.name for p in folder.iterdir())
        found = sorted(stem for stem, _ in lone(folder))
        bad += [f"lone stems were {found}, want ['deploy', 'x']"] * (found != ["deploy", "x"])
        bad += ["a complete stem was flagged"] * any(stem in found for stem in ("login", "api"))
        bad += ["the folder was written to"] * (sorted(p.name for p in folder.iterdir()) != before)
    with tempfile.TemporaryDirectory() as tmp:
        full = Path(tmp)
        for name in ["a.1", "a.2", "b.1", "b.2"]:
            (full / name).write_text("r", encoding="utf-8")
        bad += ["a packet with every stem complete reported lone stems"] * (lone(full) != [])
    bad += ["a missing folder was not refused"] * (main(Path(tempfile.gettempdir()) / "no-such-packet-dir") != 2)
    for item in bad:
        print("  " + item)
    print("receipts.pair FAILED" if bad else "receipts.pair OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit("usage: receipts_pair.py PACKET_DIR")
    sys.exit(main(Path(sys.argv[1])))
