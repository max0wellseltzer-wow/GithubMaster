"""cache.knee: Finds the start size past which the cache-read figure falls below half its best, from the proof log.

    python -S -B .claude/hooks/cache_knee.py [proof.tsv]       reads scratch/cache/proof.tsv, prints the knee in bytes
    python cache_knee.py --selftest

Card 158, bred from cache.price x lagrange-points (pollination: price gives the cost of breaking the cache; the knee
is the start size where the cache stops paying). Input: the rows cache.proof writes, `start <time> <chunk> <sha> <bytes>`
and `read <time> - <cache_read_tokens> -`. A session is the start rows since the previous read row, summed, paired with
that read row. Sessions are cut into five bins by start bytes; the knee is the first bin whose median cache read is
under half the best bin's median. The log is also split into two halves in time order; the knee is printed for each,
and a move of over 30 percent is flagged. Under 30 sessions: no knee is printed.
Builds the core only: "cost per right answer" needs right answers, which the proof log does not hold, so the knee is
on cache reads, not on cost per right answer. Read only; silent when there is no log. Cost every session: 0 at start;
nothing runs unless asked. Measured: not measured.
"""

from __future__ import annotations

import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

MIN, BINS = 30, 5


def sessions(text: str) -> list:
    pairs, start = [], 0
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) >= 5 and parts[0] == "start" and parts[4].isdigit():
            start += int(parts[4])
        elif len(parts) >= 4 and parts[0] == "read" and parts[3].isdigit():
            pairs.append((start, int(parts[3])))
            start = 0
    return pairs


def knee(pairs: list):
    if len(pairs) < MIN:
        return None
    pairs = sorted(pairs)
    size = len(pairs) // BINS
    bins = [pairs[i * size:(i + 1) * size] if i < BINS - 1 else pairs[i * size:] for i in range(BINS)]
    stats = [(statistics.median(s for s, _ in b), statistics.median(r for _, r in b)) for b in bins]
    best = max(r for _, r in stats)
    for size_bytes, reads in stats:
        if best and reads < best / 2:
            return int(size_bytes)
    return None


def report(pairs: list) -> str:
    if len(pairs) < MIN:
        return f"{len(pairs)} logged sessions, under {MIN}: no knee"
    whole, half = knee(pairs), len(pairs) // 2
    first, second = knee(pairs[:half]), knee(pairs[half:])
    line = f"knee {whole} bytes over {len(pairs)} sessions (halves: {first}, {second})"
    if whole and first and second and abs(first - second) > 0.30 * whole:
        line += "; the knee moves over 30 percent between halves: not trusted"
    return line


def main(argv: list) -> int:
    path = Path(argv[0]) if argv else Path("scratch") / "cache" / "proof.tsv"
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    print(report(sessions(text)))
    return 0


def selftest() -> int:
    bad = []
    rows, tokens = [], []
    for n in range(40):
        size = 1000 * (n + 1)
        rows += [f"start\tt{n}\tCLAUDE.md\tabc\t{size}"]
        rows += [f"read\tt{n}\t-\t{90000 if size < 20000 else 5000}\t-"]
    pairs = sessions("\n".join(rows) + "\n")
    bad += [f"{len(pairs)} sessions read, not 40"] * (len(pairs) != 40)
    got = knee(pairs)
    bad += [f"knee {got} is not in the 20000 to 24000 band"] * (got is None or not 20000 <= got <= 24000)
    bad += ["under 30 sessions printed a knee"] * (knee(pairs[:29]) is not None)
    bad += ["a log with no reads printed a knee"] * (knee(sessions("start\tt\tc\tx\t5000\n") * 40) is not None)
    bad += ["a missing log is not silent"] * (main([str(Path(tempfile.mkdtemp()) / "none.tsv")]) != 0)
    print("cache.knee " + ("FAILED" if bad else "OK"))
    for item in bad:
        print("  " + item)
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv[1:]))
