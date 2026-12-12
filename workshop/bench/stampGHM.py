"""stampGHM.py: which version of the pieces a research page's verdict is about, and whether that version is still current.

    python -B workshop/bench/stampGHM.py stamp <preset>     the one line to paste into a page that prints a verdict
    python -B workshop/bench/stampGHM.py check              every research page: its stamps CURRENT or STALE; unstamped verdict pages
    python -B workshop/bench/stampGHM.py --selftest

CONSTITUTION article 8 promised this: "a verdict printed in a research page does not yet say which pieces_sha it was
about". A page that prints a verdict carries a line `pieces_sha: <preset> <12 hex>` (what `stamp` prints, from
benchGHM.pieces_sha, the hash every usage row already carries). `check` recomputes each stamp's hash now: the same is
CURRENT, a different one is STALE (the pieces changed since, so the verdict is about pieces that are gone; or only line
endings differ, as on a Windows checkout), and a preset no longer there is UNKNOWN.
A verdict page is one with a table whose header has a `verdict` cell. One with no stamp is listed and counted, never
failed: pages written before this have none, and making the count zero by stamping them without re-measuring would move
the number and not the thing (order 99). The check prints its coverage: pages read, with a verdict table, stamped.
It never edits a page. Cost to a session: nothing; on command only; reads files. Standard library only.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
sys.path.insert(0, str(HERE))
import retireGHM  # noqa: E402   loads benchGHM by path: one way to reach pieces_sha

STAMP = re.compile(r"^pieces_sha:\s+([\w.+-]+)\s+([0-9a-f]{12})\s*$", re.M)
HEADER = re.compile(r"^\|(?:[^|\n]*\|)*\s*$", re.M)


def stamp_has_verdict(text: str) -> bool:
    """The page has a markdown table whose header row has a cell that is `verdict` (any case)."""
    return any(any(cell.strip().lower() == "verdict" for cell in line.strip().strip("|").split("|"))
               for line in HEADER.findall(text) if line.startswith("|") and "---" not in line)


def stamp_check(root: Path, current) -> tuple:
    """(lines, counts) for every .md under root: counts = pages, verdict pages, stamped verdict pages, stale, unknown."""
    pages = sorted(root.rglob("*.md"))
    lines, n = [], dict.fromkeys(("pages", "verdict", "stamped", "stale", "unknown"), 0)
    n["pages"] = len(pages)
    for path in pages:
        text = path.read_text(encoding="utf-8", errors="replace")
        has = stamp_has_verdict(text)
        n["verdict"] += has
        found = STAMP.findall(text)
        n["stamped"] += bool(has and found)
        for preset, sha in found:
            now = current(preset)
            word = "UNKNOWN (preset not found)" if now is None else "CURRENT" if now == sha else f"STALE (now {now})"
            n["unknown"] += now is None
            n["stale"] += now is not None and now != sha
            lines.append(f"{path.relative_to(root).as_posix()}: {preset} {sha}: {word}")
        if has and not found:
            lines.append(f"{path.relative_to(root).as_posix()}: prints a verdict table, no pieces_sha stamp")
    return lines, n


def stamp_main(argv: list) -> int:
    bench = retireGHM.retire_bench()

    def now(preset: str):
        try:
            return bench.pieces_sha(preset)
        except (Exception, SystemExit):
            return None
    if argv[:1] == ["stamp"] and len(argv) == 2:
        sha = now(argv[1])
        print(f"pieces_sha: {argv[1]} {sha}" if sha else f"no preset named {argv[1]} (or it is `bare`, which has no pieces)")
        return 0 if sha else 1
    if argv[:1] == ["check"]:
        lines, n = stamp_check(GM / "workshop/research", now)
        print("\n".join(lines))
        print(f"coverage: {n['pages']} research pages read; {n['verdict']} print a verdict table; {n['stamped']} of those are stamped; "
              f"stamps: {n['stale']} STALE, {n['unknown']} UNKNOWN. Unstamped pages are a count, not a failure.")
        return 0
    print(__doc__)
    return 2


def stamp_selftest() -> int:
    """A made-up research folder: a stamped page whose hash is current, a stale one, an unknown preset, a verdict page
    with no stamp, a page with a table but no verdict column, and a page with only prose; the counts are compared to the
    ones expected, and no page is written."""
    table = "| arm | Verdict |\n|---|---|\n| a | RIGHT |\n"
    bad = []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for name, body in {"cur.md": f"{table}\npieces_sha: p1 aaaaaaaaaaaa\n", "old.md": f"{table}\npieces_sha: p1 bbbbbbbbbbbb\n",
                           "gone.md": f"{table}\npieces_sha: p9 cccccccccccc\n", "none.md": table,
                           "plain.md": "| arm | cost |\n|---|---|\n| a | 1 |\n", "prose.md": "the verdict is clear\n"}.items():
            (root / name).write_text(body, encoding="utf-8")
        before = {p.name: p.read_text(encoding="utf-8") for p in root.glob("*.md")}
        lines, n = stamp_check(root, lambda preset: "aaaaaaaaaaaa" if preset == "p1" else None)
        text = "\n".join(lines)
        bad += [f"counts {n}"] * (n != {"pages": 6, "verdict": 4, "stamped": 3, "stale": 1, "unknown": 1})
        bad += ["current not said"] * ("cur.md: p1 aaaaaaaaaaaa: CURRENT" not in text)
        bad += ["stale not said"] * ("old.md: p1 bbbbbbbbbbbb: STALE (now aaaaaaaaaaaa)" not in text)
        bad += ["unknown not said"] * ("gone.md: p9 cccccccccccc: UNKNOWN" not in text)
        bad += ["unstamped verdict page not listed"] * ("none.md: prints a verdict table, no pieces_sha stamp" not in text)
        bad += ["a page with no verdict column was listed"] * ("plain.md" in text or "prose.md" in text)
        bad += ["a page was written"] * (before != {p.name: p.read_text(encoding="utf-8") for p in root.glob("*.md")})
        bad += ["a malformed stamp was read"] * (STAMP.findall("pieces_sha: p1 abc\npieces_sha: p1 AAAAAAAAAAAA\n") != [])
    print("STAMPGHM selftest:", "OK" if not bad else "FAILED: " + "; ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(stamp_selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(stamp_main(sys.argv[1:]))
