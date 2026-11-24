"""Every bench run kept as one line a person can read: the ledger is appended to, never rewritten.

    python ledger_record.py record <usage.txt> <ledger.md>     # one line per row not yet in the ledger
    python ledger_record.py summary <ledger.md>                # runs, right, min-median-max usd per group

A line is `date|sheet|machine|model|task|arm|verdict|usd|turns|transcript`. A run is known by date + arm + task, so
a row of a two-phase question has `#<phase>` after its task. machine is the first two segments of the row's repo
path. A row that is not a JSON object with t, arm, q and a numeric cost is skipped and counted, never guessed at.
Standard library only; stands alone.
"""

import json
import statistics
import sys
from pathlib import Path

HEADER = ["# Bench ledger: one line per run, appended, never rewritten.", "# date|sheet|machine|model|task|arm|verdict|usd|turns|transcript"]


def line_of(row: dict) -> str:
    """The ledger line of one usage row; raises on a row that lacks what a run is known by."""
    task = str(row["q"]) + (f"#{row['phase']}" if row.get("phase") else "")
    machine = "/".join(str(row.get("repo") or "-").replace("\\", "/").split("/")[:2 + str(row.get("repo")).startswith("/")])
    cells = [row["t"], row.get("sheet") or "-", machine, row.get("model") or "-", task, row["arm"], row.get("verdict") or "-",
             f"{float(row['cost_list_usd']):.4f}", row.get("turns", "-"), row.get("transcript") or "-"]
    return "|".join(str(cell).replace("|", "/").replace("\n", " ") for cell in cells)


def runs(ledger: Path) -> list:
    """The ledger's lines as lists of ten cells; headers and anything else are left out."""
    text = ledger.read_text(encoding="utf-8") if ledger.is_file() else ""
    return [cells for cells in (line.split("|") for line in text.splitlines() if not line.startswith("#")) if len(cells) == 10]


def record(usage: Path, ledger: Path) -> tuple:
    """Append the rows the ledger lacks. Returns (added, already there, skipped as malformed)."""
    have = {(c[0], c[5], c[4]) for c in runs(ledger)}
    new, old, skipped = [], 0, 0
    for raw in filter(str.strip, usage.read_text(encoding="utf-8").splitlines()):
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
        fresh = not ledger.is_file() or not ledger.read_text(encoding="utf-8").strip()
        with ledger.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(HEADER * fresh + new) + "\n")
    return len(new), old, skipped


def summary(ledger: Path) -> list:
    """One line per (sheet, model, task, arm): runs, how many RIGHT, min-median-max usd."""
    groups = {}
    for c in runs(ledger):
        groups.setdefault((c[1], c[3], c[4], c[5]), []).append((c[6] == "RIGHT", float(c[7])))
    return ["|".join(key) + f"|runs {len(got)}|right {sum(r for r, _ in got)}|usd "
            + "-".join(f"{f(usd for _, usd in got):.4f}" for f in (min, statistics.median, max))
            for key, got in sorted(groups.items())]


def selftest() -> int:
    import tempfile
    folder = Path(tempfile.mkdtemp())
    usage, ledger = folder / "usage.txt", folder / "kept" / "ledger.md"
    row = lambda t, usd, verdict="RIGHT", **more: json.dumps({"t": t, "repo": "C:/Shop/.claude/worktrees/x", "arm": "bare",
                                                              "model": "haiku", "sheet": "s.toml 1", "q": "find", "verdict": verdict, "turns": 3, "cost_list_usd": usd, **more})
    planted = [row("d1", 0.10), row("d2", 0.30, "WRONG"), row("d3", 0.20), row("d4", 1.0, phase=1), row("d4", 2.0, phase=2),
               "{not json", json.dumps({"t": "d5", "arm": "bare"}), row("d6", None), row("d1", 0.10)]
    usage.write_text("\n".join(planted) + "\n", encoding="utf-8")
    first = record(usage, ledger)
    before = ledger.read_text(encoding="utf-8")
    second = record(usage, ledger)
    usage.write_text(usage.read_text(encoding="utf-8") + row("d7", 0.40) + "\n", encoding="utf-8")
    third = record(usage, ledger)
    after, lines = ledger.read_text(encoding="utf-8"), summary(ledger)
    bad = []
    bad += [f"first record gave {first}, not 5 added, 1 repeat, 3 malformed"] * (first != (5, 1, 3))
    bad += [f"recording twice added lines: {second}"] * (second != (0, 6, 3) or ledger.read_text(encoding="utf-8")[:len(before)] != before)
    bad += ["a new row was not appended after the old lines, or old lines changed"] * (third[0] != 1 or not after.startswith(before) or after.count("\n") != 8)
    bad += ["the header is missing or written twice"] * (after.count(HEADER[0]) != 1)
    bad += [f"machine is not the repo's first two segments: {runs(ledger)[0][2]}"] * (runs(ledger)[0][2] != "C:/Shop")
    hand = "s.toml 1|haiku|find|bare|runs 4|right 3|usd 0.1000-0.2500-0.4000"     # 0.10 0.30 0.20 0.40, counted by hand
    bad += [f"summary is not the hand count: {lines}"] * (hand not in lines or len(lines) != 3)
    bad += ["phases of one question were merged"] * ("s.toml 1|haiku|find#2|bare|runs 1|right 1|usd 2.0000-2.0000-2.0000" not in lines)
    for item in bad:
        print("  " + item)
    print("LEDGER RECORD FAILED" if bad else f"LEDGER RECORD OK ({first[0] + third[0]} runs kept, {first[2]} malformed skipped, second record added 0)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("verb", choices=["record", "summary", "selftest"])
    parser.add_argument("paths", nargs="*", type=Path)
    args = parser.parse_args()
    if args.verb == "selftest":
        sys.exit(selftest())
    if len(args.paths) != (2 if args.verb == "record" else 1) or not args.paths[0].is_file():
        parser.error("record <usage.txt> <ledger.md> | summary <ledger.md>; the first file must exist")
    if args.verb == "record":
        print("ledger: {} added, {} already there, {} malformed skipped".format(*record(*args.paths)))
    else:
        print("\n".join(summary(args.paths[0])))
