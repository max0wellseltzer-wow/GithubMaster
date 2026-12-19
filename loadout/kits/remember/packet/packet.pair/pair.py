"""pair.py A B: lines up two handoffs and marks only the lines that disagree. No model.

    python -S -B pair.py by_code.md by_model.md    prints "CHECK a: <line>" / "CHECK b: <line>" for lines with no mate
    python -S -B pair.py --require PACKET_DIR REQUIRED    names/globs in REQUIRED (one a line) that no packet file matches; exit 1 if any
    python -S -B pair.py --selftest

A line has a mate when the other handoff holds a line sharing at least half of its words AND the same numbers.
Carries the required-list check from proof.regulator (folded 2026-12-18).
Core only: it lines two files up; making the second handoff (a small model, its cost printed) is the caller's.
"""

import fnmatch
import re
import sys
from pathlib import Path

SHARE = 0.5


def parts(line: str) -> tuple[set, set]:
    low = line.lower()
    return set(re.findall(r"[a-z]{3,}", low)), set(re.findall(r"\d+(?:\.\d+)?", low))


def mate(line: str, others: list) -> bool:
    words, nums = parts(line)
    for other in others:
        w2, n2 = parts(other)
        if words and nums == n2 and len(words & w2) / len(words | w2) >= SHARE:
            return True
        if not words and nums and nums == n2:
            return True
    return False


def pair(a: str, b: str) -> list[str]:
    la = [x.strip() for x in a.splitlines() if x.strip() and not x.startswith("#")]
    lb = [x.strip() for x in b.splitlines() if x.strip() and not x.startswith("#")]
    return [f"CHECK a: {x}" for x in la if not mate(x, lb)] + [f"CHECK b: {x}" for x in lb if not mate(x, la)]


def absent(packet: Path, wanted: list) -> list:
    """Names or glob patterns in `wanted` ('#' lines and blanks skipped) that no file in the packet folder matches."""
    have = [f.relative_to(packet).as_posix() for f in sorted(packet.rglob("*")) if f.is_file()]
    want = [w.strip() for w in wanted if w.strip() and w.strip()[0] != "#"]
    hit = lambda w: any(fnmatch.fnmatch(h, w) or fnmatch.fnmatch(h.split("/")[-1], w) for h in have)
    return [w for w in want if not hit(w)]


def require(argv: list) -> int:
    try:
        gone = absent(Path(argv[0]), Path(argv[1]).read_text(encoding="utf-8").splitlines())
    except OSError as err:
        print(f"cannot read: {err}")
        return 2
    print("\n".join(f"MISSING {g}" for g in gone) or "nothing required is missing")
    return 1 if gone else 0


def selftest() -> int:
    a = "# Now\n- login fix committed abc1234\n- 12 tests pass\n- never touch the cache\n"
    bad = []
    bad += ["agreeing pair spoke"] * bool(pair(a, a.replace("committed", "committed in").replace("# Now", "# Hand")))
    out = pair(a, "- login fix committed abc1234\n- 13 tests pass\n- never touch the cache\n")
    bad += ["number flip"] * (out != ["CHECK a: - 12 tests pass", "CHECK b: - 13 tests pass"])
    out = pair(a, "- login fix committed abc1234\n- 12 tests pass\n")
    bad += ["missing line"] * (out != ["CHECK a: - never touch the cache"])
    bad += ["empty"] * bool(pair("", ""))
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        packet = Path(tmp, "p")
        (packet / "sub").mkdir(parents=True)
        for name in ("summary.md", "sub/receipt-1.json", "log.txt"):
            (packet / name).write_text("x")
        got = absent(packet, ["# parts", "summary.md", "receipt-*.json", "sub/receipt-*.json", "", "signed.pdf", "*.csv"])
        bad += [f"required missing wrong {got}"] * (got != ["signed.pdf", "*.csv"])
        bad += ["false missing"] * bool(absent(packet, ["summary.md", "log.txt"]))
        req = Path(tmp, "req.txt")
        req.write_text("summary.md\nsigned.pdf\n")
        bad += ["require exit"] * (require([str(packet), str(req)]) != 1)
    for item in bad:
        print("  " + item)
    print("PACKET PAIR FAILED" if bad else "PACKET PAIR OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--require"] and len(sys.argv) == 4:
        sys.exit(require(sys.argv[2:4]))
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    found = pair(*(open(p, encoding="utf-8").read() for p in sys.argv[1:3]))
    print("\n".join(found) or "agree")
    sys.exit(1 if found else 0)
