"""cache.pins: lines in start files that change by themselves: versions, dates, counts and the word `latest`.

    python cache_pins.py [FILE...]      prints `file:line: kind: text`; no FILE = the start sources (cache.blame's list)
    python cache_pins.py --selftest

Card 145, bred from cache.startfile (guards edits) x context-version-premortem (find what will go stale before it breaks
the prefix). Kinds: version (1.2.3, v2.0), date (2026-11-30), count (`12 files`, `3 tests`), latest. Read only; prints
nothing when it finds nothing; 0 tokens at start. Core only: regexes, no judgement of whether a line ever changes, so
the card's false-alarm floor is not proven. Measured: not measured. Standard library only.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cache.blame")] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import cache_blame  # noqa: E402
import hookkit as kit  # noqa: E402

KINDS = (("version", re.compile(r"\bv?\d+\.\d+\.\d+\b")),
         ("date", re.compile(r"\b(?:19|20)\d\d-\d\d-\d\d\b")),
         ("count", re.compile(r"\b\d+\+? (?:files?|tests?|pieces?|cards?|tools?|hooks?|skills?|lines?|commits?|packages?)\b", re.I)),
         ("latest", re.compile(r"\blatest\b", re.I)))


def pins(path: Path) -> list[tuple[int, str, str]]:
    """(line number, kind, line text) for every pinned claim; one row per kind per line; code fences are skipped."""
    found, fenced = [], False
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    for n, line in enumerate(lines, 1):
        fenced ^= line.lstrip().startswith("```")
        if not fenced:
            found += [(n, kind, line.strip()[:100]) for kind, rx in KINDS if rx.search(line)]
    return found


def main(argv: list[str]) -> int:
    top = Path.cwd()
    files = [Path(a) for a in argv] or [top / rel for rel in cache_blame.sources(top)]
    for f in files:
        for n, kind, text in pins(f):
            print(f"{f}:{n}: {kind}: {text}")
    return 0


def selftest() -> int:
    top = kit.sandbox()
    f = top / "CLAUDE.md"
    f.write_text("Use tool 2.4.1 here.\nRun date 2026-11-30.\nWe have 12 files and 3 tests.\nGet the latest build.\n"
                 "plain line\n```\nv9.9.9 in code\n```\n")
    got = pins(f)
    bad = ["version missed"] * ((1, "version", "Use tool 2.4.1 here.") not in got)
    bad += ["date missed"] * (not any(k == "date" for _, k, _ in got))
    bad += ["count missed"] * (not any(k == "count" and n == 3 for n, k, _ in got))
    bad += ["latest missed"] * (not any(k == "latest" for _, k, _ in got))
    bad += ["fence flagged"] * any(n >= 6 for n, _, _ in got)
    (top / "quiet.md").write_text("Nothing pinned here.\nUse the tool.\n")
    bad += ["false alarm"] * bool(pins(top / "quiet.md") or pins(top / "missing.md"))
    return kit.report("cache.pins", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
