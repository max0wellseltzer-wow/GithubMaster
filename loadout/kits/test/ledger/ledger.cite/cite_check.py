"""Check: a number that names its row says what the row says. Installed by ledger.cite as .claude/hooks/cite_check.py
and run by the gate (config/checks.txt). Standard library only.

    python cite_check.py [--usage FILE ...] [PATH ...]      every tag in PATH (default: every .md and .py git tracks)
    python cite_check.py --suggest PAGE [--usage FILE ...]  each untagged number on PAGE that one row alone holds

A tag follows its number: `0.356 {row <time> <arm> <field>}`, such as `{row 2026-11-24T07:26:37 race-denytools
cost_list_usd}` after 0.356. The row is a bench usage row (default workshop/bench/usage.d/, one file per row, or usage.txt), named by its time
and arm; a resume row's phase is `arm#2`. The number is recomputed from the row at the precision it is written:
0.356 stands for 0.35585, 48,654 only for 48654. A tag
whose row is missing, named twice, or whose field is not a number is refused like a wrong number. Exit 1 names each.
--suggest proposes tags and writes nothing: a number of three digits or more that equals one field of exactly one
row, looking first among the rows of the arms the same line names.
    python cite_check.py --quote ID [LEDGER]    print a claim row with its limit ("NO LIMIT" if it has none)
    python cite_check.py --lineage LEDGER       rows whose source file is newer than the row's date (exit 1)
LEDGER is JSON lines, default config/claims.jsonl: {"id", "claim", "limit", "source", "date"}; a date alone ends that day.
Carries the quote-with-limit from claims.carry and the source-age check from claims.lineage (folded 2026-12-18).
"""

import datetime
import json
import re
import subprocess
import sys
from pathlib import Path


def quote(lines: list, rid: str):
    """`id: claim | limit: ...` for the ledger row with that id; a row with no limit says NO LIMIT."""
    rows_ = [r for r in map(_row, lines) if str(r.get("id")) == rid]
    if not rows_:
        return None
    limit = str(rows_[0].get("limit") or "").strip()
    return "%s: %s | limit: %s" % (rid, rows_[0].get("claim", ""), limit or "NO LIMIT")


def _row(text: str) -> dict:
    try:
        row = json.loads(text)
    except ValueError:
        return {}
    return row if isinstance(row, dict) else {}


def lineage(lines: list, base: Path = Path(".")) -> list:
    """Rows whose source file was written after the row's date, or is gone."""
    faults = []
    for row in filter(None, map(_row, lines)):
        try:
            end = datetime.datetime.fromisoformat(str(row["date"]))
            end += datetime.timedelta(days=1) if len(str(row["date"])) <= 10 else datetime.timedelta()
            name = str(row["source"])
        except (ValueError, KeyError):
            continue
        path = base / name
        if not path.exists():
            faults.append(f"{row.get('id')}: {name} gone")
        elif datetime.datetime.fromtimestamp(path.stat().st_mtime) > end:
            stamp = datetime.datetime.fromtimestamp(path.stat().st_mtime)
            faults.append(f"{row.get('id')}: {name} written {stamp:%Y-%m-%d %H:%M}, after the row ({row['date']})")
    return faults


TAG = re.compile(r"\$?(\d[\d,]*(?:\.\d+)?)%?\s*\{row (\S+) (\S+) (\w+)\}")
NUMBER = re.compile(r"(?<![\w.#{])\$?(\d[\d,]*(?:\.\d+)?)(?![\w.]*\})(?!\s*\{row )")
DEFAULT = (Path("workshop/bench/usage.txt"), Path("workshop/bench/usage.d"))   # usage.d: the log, one file per row


def rows(files: list[Path]) -> dict[tuple, list[dict]]:
    """Each usage row by (time, arm). A damaged or non-UTF-8 line (an interrupted bench append) is skipped: it is
    no row, so a tag naming it is refused as missing, and the check never dies of it."""
    keyed: dict[tuple, list[dict]] = {}
    for path in files:
        for raw in path.read_bytes().splitlines():
            try:
                row = json.loads(raw.decode("utf-8")) if raw.startswith(b"{") else None
            except ValueError:                      # UnicodeDecodeError and JSONDecodeError both are
                continue
            if row is not None:                     # a line from "{" that parses is an object
                arm = str(row.get("arm")) + (f"#{row['phase']}" if "phase" in row else "")
                keyed.setdefault((row.get("t"), arm), []).append(row)
    return keyed


def agrees(written: str, value) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    places = len(written.split(".")[1]) if "." in written else 0
    return round(float(value), places) == float(written.replace(",", ""))


def faults(text: str, keyed: dict) -> list[str]:
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        for written, t, arm, field in TAG.findall(line):
            found = keyed.get((t, arm), [])
            if len(found) != 1:
                out.append(f"line {n}: {written} names {t} {arm}: {len(found)} rows hold that name, not 1")
            elif not agrees(written, found[0].get(field)):
                out.append(f"line {n}: {written} is not {t} {arm} {field}, which is {found[0].get(field)!r}")
    return out


def suggest(text: str, keyed: dict) -> list[str]:
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        named = [key for key in keyed if re.search(rf"(?<![\w~-]){re.escape(key[1])}(?![\w~-])", line)]
        for written in dict.fromkeys(NUMBER.findall(line)):
            if len(written.replace(",", "").replace(".", "")) < 3:
                continue
            for pool in (named, list(keyed)) if named else (list(keyed),):
                hits = sorted((len(field), field, t, arm) for t, arm in pool for row in keyed[(t, arm)]
                              if len(keyed[(t, arm)]) == 1 for field, value in row.items() if agrees(written, value))
                if hits and len({hit[2:] for hit in hits}) == 1:      # one row; its shortest field (cache_write, not _1h)
                    out.append(f"line {n}: {written} {{row {hits[0][2]} {hits[0][3]} {hits[0][1]}}}")
                if hits:
                    break
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*", type=Path)
    ap.add_argument("--usage", action="append", type=Path)
    ap.add_argument("--suggest", type=Path, metavar="PAGE")
    ap.add_argument("--quote", metavar="ID")
    ap.add_argument("--lineage", type=Path, metavar="LEDGER")
    a = ap.parse_args()
    if a.quote or a.lineage:
        ledger = a.lineage or (a.paths[0] if a.paths else Path("config/claims.jsonl"))
        try:
            rows_ = ledger.read_text(encoding="utf-8").splitlines()
        except OSError as err:
            sys.exit(f"no ledger: {err}")
        if a.quote:
            line = quote(rows_, a.quote)
            print(line or f"no row {a.quote}")
            sys.exit(0 if line else 1)
        found = lineage(rows_)
        print("\n".join(found) or "every cited file is older than its row")
        sys.exit(1 if found else 0)
    keyed = rows([f for p in a.usage or DEFAULT for f in (sorted(p.glob("*.txt")) if p.is_dir() else [p]) if f.is_file()])
    if a.suggest:
        print("\n".join(suggest(a.suggest.read_text(encoding="utf-8"), keyed)) or "no number on that page is one row's alone")
        sys.exit(0)
    paths = a.paths or [Path(p) for p in subprocess.run(["git", "ls-files", "*.md", "*.py"], capture_output=True,
                                                         text=True).stdout.splitlines()]
    bad = [f"{p.as_posix()} {fault}" for p in paths if p.is_file()
           for fault in faults(p.read_text(encoding="utf-8", errors="replace"), keyed)]
    print("\n".join(bad) if bad else f"CITE OK ({len(paths)} files; every tagged number is its row's)")
    sys.exit(1 if bad else 0)
