"""Every bench run kept as one line a person can read: the ledger is appended to, never rewritten.

    python ledger_record.py record <usage.txt> <ledger.md>     # one line per row not yet in the ledger
    python ledger_record.py summary <ledger.md>                # runs, right, min-median-max usd per group

A line is `date|sheet|root|model|task|arm|verdict|usd|turns|transcript`. A run is known by date + arm + task, so
a row of a two-phase question has `#<phase>` after its task. root is the first two segments of the row's repo
path (a drive and folder, not a host name). transcript is the path as the bench wrote it; that file may be gone.
A row is skipped and counted, never guessed at, unless it is a JSON object whose t, arm and q are plain one-line
text (no `|`, no line break, no `#` in q or at the start of t) and whose cost is a finite number.
Both files are read as UTF-8, with or without a byte order mark. Standard library only; stands alone.
"""

import json
import math
import statistics
import sys
from pathlib import Path

HEADER = ["# Bench ledger: one line per run, appended, never rewritten.", "# date|sheet|root|model|task|arm|verdict|usd|turns|transcript"]


def text_of(path: Path) -> str:
    """The file's text, "" where there is none; a file that is not UTF-8 ends the run with one plain line."""
    try:
        return path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    except UnicodeDecodeError:
        raise SystemExit(f"ledger: {path} is not UTF-8 text; save it as UTF-8 and run again. Nothing was written.")


def clean(cell) -> str:
    """One cell as it is written: no cell divider, and every run of spaces or line breaks is one space."""
    return " ".join(str(cell).replace("|", "/").split())


def line_of(row: dict) -> str:
    """The ledger line of one usage row; raises on a row that lacks what a run is known by."""
    usd, task = row["cost_list_usd"], row["q"] + (f"#{row['phase']}" if row.get("phase") is not None else "")
    known = [row["t"], task, row["arm"]]        # written unchanged or not at all: two runs must never share a key
    if isinstance(usd, bool) or not isinstance(usd, (int, float)) or not math.isfinite(usd) or "#" in row["q"] \
            or any(not isinstance(k, str) or not k or clean(k) != k for k in known) or row["t"].startswith("#"):
        raise ValueError("not a run")
    path = str(row.get("repo") or "-").replace("\\", "/")
    root = path[:len(path) - len(path.lstrip("/"))] + "/".join([part for part in path.split("/") if part][:2])
    cells = [row["t"], row.get("sheet") or "-", root, row.get("model") or "-", task, row["arm"], row.get("verdict") or "-",
             f"{usd:.4f}", row.get("turns", "-"), row.get("transcript") or "-"]
    return "|".join(clean(cell) or "-" for cell in cells)


def runs(ledger: Path) -> list:
    """The ledger's lines as lists of ten cells; headers and anything else are left out."""
    return [cells for cells in (line.split("|") for line in text_of(ledger).splitlines() if not line.startswith("#")) if len(cells) == 10]


def record(usage: Path, ledger: Path) -> tuple:
    """Append the rows the ledger lacks. Returns (added, already there, skipped as malformed)."""
    have = {(c[0], c[5], c[4]) for c in runs(ledger)}
    new, old, skipped = [], 0, 0
    for raw in filter(str.strip, text_of(usage).splitlines()):
        try:
            cells = line_of(json.loads(raw)).split("|")
        except (ValueError, TypeError, KeyError):
            skipped += 1
            continue
        key = (cells[0], cells[5], cells[4])
        old += key in have
        if key not in have:
            have.add(key)
            new.append("|".join(cells))
    if new:
        ledger.parent.mkdir(parents=True, exist_ok=True)
        text = text_of(ledger)
        with ledger.open("a", encoding="utf-8", newline="\n") as handle:       # a last line left unended is ended first
            handle.write("\n" * (text != "" and not text.endswith("\n")) + "\n".join(HEADER * (not text.strip()) + new) + "\n")
    return len(new), old, skipped


def summary(ledger: Path) -> list:
    """One line per (sheet, model, task, arm): runs, how many RIGHT, min-median-max usd; then any unreadable lines, counted."""
    groups, unreadable = {}, 0
    for c in runs(ledger):
        try:
            usd = float(c[7])
        except ValueError:
            usd = math.nan
        if math.isfinite(usd):
            groups.setdefault((c[1], c[3], c[4], c[5]), []).append((c[6] == "RIGHT", usd))
        unreadable += not math.isfinite(usd)
    return ["|".join(key) + f"|runs {len(got)}|right {sum(r for r, _ in got)}|usd "
            + "-".join(f"{f(usd for _, usd in got):.4f}" for f in (min, statistics.median, max))
            for key, got in sorted(groups.items())] + [f"{unreadable} lines with an unreadable usd skipped"] * (unreadable > 0)


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        bad, kept, skipped = selftest_in(Path(folder))
    for item in bad:
        print("  " + item)
    print("LEDGER RECORD FAILED" if bad else f"LEDGER RECORD OK ({kept} runs kept, {skipped} malformed skipped, second record added 0)")
    return 1 if bad else 0


def selftest_in(folder: Path) -> tuple:
    usage, ledger = folder / "usage.txt", folder / "kept" / "ledger.md"
    row = lambda t, usd, verdict="RIGHT", **more: json.dumps({"t": t, "repo": "C:/Shop/.claude/worktrees/x", "arm": "bare",
                                                              "model": "haiku", "sheet": "s.toml 1", "q": "find", "verdict": verdict, "turns": 3, "cost_list_usd": usd, **more})
    malformed = ["{not json", json.dumps({"t": "d5", "arm": "bare"}), row("d6", None), row("d6", float("nan")), row("d6", True),
                 row("d6", "0.5"), row(None, 0.1), row("#d6", 0.1), row("d6", 0.1, q="a#1"), row("d6", 0.1, q="a|b"), row("d6", 0.1, q="a\x0cb")]
    planted = [row("d1", 0.10), row("d2", 0.30, "WRONG"), row("d3", 0.20), row("d4", 1.0, phase=1), row("d4", 2.0, phase=2)] + malformed + [row("d1", 0.10)]
    usage.write_text("\n".join(planted) + "\n", encoding="utf-8")
    first = record(usage, ledger)
    before = ledger.read_text(encoding="utf-8")
    second = record(usage, ledger)
    mid = ledger.read_text(encoding="utf-8")
    usage.write_text(usage.read_text(encoding="utf-8") + row("d7", 0.40) + "\n", encoding="utf-8")
    third = record(usage, ledger)
    after, lines = ledger.read_text(encoding="utf-8"), summary(ledger)
    bad = []
    bad += [f"first record gave {first}, not 5 added, 1 repeat, {len(malformed)} malformed"] * (first != (5, 1, len(malformed)))
    bad += [f"recording twice added lines: {second}"] * (second != (0, 6, len(malformed)) or mid != before)
    bad += ["a new row was not appended after the old lines, or old lines changed"] * (third[0] != 1 or not after.startswith(before) or after.count("\n") != 8)
    bad += ["the header is missing or written twice"] * (after.count(HEADER[0]) != 1)
    bad += [f"root is not the repo's first two segments: {runs(ledger)[0][2]}"] * (runs(ledger)[0][2] != "C:/Shop")
    hand = "s.toml 1|haiku|find|bare|runs 4|right 3|usd 0.1000-0.2500-0.4000"     # 0.10 0.30 0.20 0.40, counted by hand
    bad += [f"summary is not the hand count: {lines}"] * (hand not in lines or len(lines) != 3)
    bad += ["phases of one question were merged"] * ("s.toml 1|haiku|find#2|bare|runs 1|right 1|usd 2.0000-2.0000-2.0000" not in lines)

    # A ledger a person touched (a byte order mark, a usd that is no number, no final newline) and a usage file with a mark.
    usage, ledger = folder / "marked.txt", folder / "touched.md"
    old = "d0|s.toml 1|C:/Shop|haiku|find|bare|RIGHT|0.5000|3|-"
    ledger.write_text("# by hand\nd9|s.toml 1|C:/Shop|haiku|find|bare|RIGHT|n/a|3|-\n" + old, encoding="utf-8-sig")
    usage.write_text("\n".join([row("d1", 0.10), row("d2", 0.20, transcript="a\u2028b\x0cc\rd"), row("d3", 0.30, phase=0),
                                row("d3", 0.30, repo="\\\\server\\share\\x")]) + "\n", encoding="utf-8-sig")
    fourth, fifth = record(usage, ledger), record(usage, ledger)
    cells, lines = runs(ledger), summary(ledger)
    bad += [f"a marked usage file lost a run, phase 0 was merged with no phase, or a rerun added lines: {fourth} {fifth}"] * ((fourth, fifth) != ((4, 0, 0), (0, 4, 0)))
    bad += ["an unended last line was glued to the new one"] * (old not in ledger.read_text(encoding="utf-8-sig").split("\n") or len(cells) != 6)
    bad += [f"a line break inside a cell was kept: {cells[3][9:]}"] * (cells[3][9:] != ["a b c d"])
    bad += [f"a network path's root is wrong: {cells[5][2]}"] * (cells[5][2] != "//server/share")
    hand = ["s.toml 1|haiku|find|bare|runs 4|right 4|usd 0.1000-0.2500-0.5000",                # 0.50 0.10 0.20 0.30 by hand; n/a left out
            "s.toml 1|haiku|find#0|bare|runs 1|right 1|usd 0.3000-0.3000-0.3000", "1 lines with an unreadable usd skipped"]
    bad += [f"summary of the touched ledger is not the hand count: {lines}"] * (lines != hand)
    usage.write_text(row("d8", 0.10) + "\n", encoding="utf-16")
    try:
        record(usage, ledger)
        bad.append("a usage file that is not UTF-8 was read")
    except SystemExit as refusal:
        bad += ["the refusal of a non-UTF-8 file does not name it, or lines were written"] * (str(usage) not in str(refusal) or len(runs(ledger)) != 6)
    return bad, first[0] + third[0] + fourth[0], first[2]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("verb", choices=["record", "summary", "selftest"])
    parser.add_argument("paths", nargs="*", type=Path)
    args = parser.parse_args(["selftest"] if sys.argv[1:] == ["--selftest"] else None)   # the bench asks every piece this way
    if args.verb == "selftest":
        sys.exit(selftest())
    if len(args.paths) != (2 if args.verb == "record" else 1) or not args.paths[0].is_file():
        parser.error("record <usage.txt> <ledger.md> | summary <ledger.md>; the first file must exist")
    if args.verb == "record":
        print("ledger: {} added, {} already there, {} malformed skipped".format(*record(*args.paths)))
    else:
        print("\n".join(summary(args.paths[0])))
