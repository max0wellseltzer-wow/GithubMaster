"""regulator.py PACKET_DIR REQUIRED: names (or glob patterns) in the REQUIRED list that nothing in the packet folder matches.

REQUIRED is a text file, one name or pattern a line ('#' lines and blanks skipped). A pattern is tried against each
file's path under the folder and its bare name. Prints the missing ones; exit 1 if any. Reads only. python regulator.py --selftest
"""

from __future__ import annotations

import fnmatch
import sys
import tempfile
from pathlib import Path


def missing(packet: Path, wanted: list[str]) -> list[str]:
    have = [p.relative_to(packet).as_posix() for p in packet.rglob("*") if p.is_file()]
    want = [w.strip() for w in wanted if w.strip() and not w.strip().startswith("#")]
    return [w for w in want if not any(fnmatch.fnmatch(h, w) or fnmatch.fnmatch(h.rsplit("/", 1)[-1], w) for h in have)]


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        gone = missing(Path(argv[0]), Path(argv[1]).read_text(encoding="utf-8").splitlines())
    except OSError as err:
        print(f"cannot read: {err}")
        return 2
    print("\n".join(f"MISSING {g}" for g in gone) or "nothing required is missing")
    return 1 if gone else 0


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        packet = Path(tmp, "p")
        (packet / "sub").mkdir(parents=True)
        for name in ("summary.md", "sub/receipt-1.json", "sub/receipt-2.json", "log.txt"):
            (packet / name).write_text("x")
        req = Path(tmp, "required.txt")
        req.write_text("# parts\nsummary.md\nsub/receipt-*.json\nlog.txt\n\n")
        bad = []
        bad += [f"false missing {missing(packet, req.read_text().splitlines())}"] * bool(missing(packet, req.read_text().splitlines()))
        req.write_text("summary.md\nreceipt-*.json\nsigned.pdf\n*.csv\n")
        got = missing(packet, req.read_text().splitlines())
        bad += [f"missing wrong {got}"] * (got != ["signed.pdf", "*.csv"])
        bad += ["exit"] * (main([str(packet), str(req)]) != 1)
    for item in bad:
        print("  " + item)
    print("PROOF REGULATOR FAILED" if bad else "PROOF REGULATOR OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
