"""Does each piece of a preset pay for itself, and is the whole no worse than bare?

    python books.py <preset> [--file config/books.md]     exit 1 when the sum is worse than bare
    python books.py --selftest

File rows: `preset|piece|round|cost|bought|unit`, two entries a piece a round in one row: what it cost and what it bought,
in one unit (usd, tokens, right answers). A piece pays when bought >= cost summed over its rounds; the whole is balanced
when bought >= cost per unit. No rows for a preset: NOT JUDGED (exit 0), never "balanced". Core only: no commit-time
check is wired; run it by hand or add it to a check list. Standard library only.
"""

import sys
from pathlib import Path


def judge(text: str, preset: str) -> tuple:
    """(exit code, lines)."""
    pieces, units = {}, {}
    for line in text.splitlines():
        f = [x.strip() for x in line.split("|")]
        if len(f) != 6 or f[0] != preset:
            continue
        try:
            cost, bought = float(f[3]), float(f[4])
        except ValueError:
            return 1, [f"REFUSED: a row of {preset} has no number: {line}"]
        p = pieces.setdefault((f[1], f[5]), [0.0, 0.0])
        p[0], p[1] = p[0] + cost, p[1] + bought
        u = units.setdefault(f[5], [0.0, 0.0])
        u[0], u[1] = u[0] + cost, u[1] + bought
    if not pieces:
        return 0, [f"NOT JUDGED: {preset} has no rows"]
    out = [f"{'PAYS' if b >= c else 'DOES NOT PAY'} {name}: cost {c:g}, bought {b:g} {unit}" for (name, unit), (c, b) in sorted(pieces.items())]
    worse = [u for u, (c, b) in units.items() if b < c]
    out.append(("WORSE THAN BARE in " + ", ".join(worse)) if worse else "BALANCED: no worse than bare")
    return (1 if worse else 0), out


def selftest() -> int:
    good = "p|a|1|10|30|tokens\np|b|1|5|5|tokens\nq|z|1|9|1|usd\n"
    bad = []
    code, out = judge(good, "p")
    bad += ["a sound preset was not balanced"] * (code != 0 or "BALANCED" not in out[-1])
    code, out = judge(good + "p|c|1|50|0|tokens\n", "p")
    bad += ["a losing preset passed"] * (code != 1 or not any(x.startswith("DOES NOT PAY c") for x in out))
    code, out = judge(good, "q")
    bad += ["a losing q passed"] * (code != 1)
    code, out = judge(good, "none")
    bad += ["empty preset judged, not 'NOT JUDGED'"] * (code != 0 or not out[0].startswith("NOT JUDGED"))
    bad += ["units were mixed"] * (judge("p|a|1|10|1|usd\np|b|1|1|10|tokens\n", "p")[0] != 1)
    for item in bad:
        print("  " + item)
    print("ledger.books FAILED" if bad else "ledger.books OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    path = Path(argv[argv.index("--file") + 1] if "--file" in argv else "config/books.md")
    words = [a for a in argv if a not in ("--file", str(path))]
    if not words or not path.is_file():
        print("usage: books.py <preset> [--file config/books.md]" + ("" if path.is_file() else f"   (no file {path})"))
        return 2
    code, out = judge(path.read_text(encoding="utf-8-sig"), words[0])
    print("\n".join(out))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
