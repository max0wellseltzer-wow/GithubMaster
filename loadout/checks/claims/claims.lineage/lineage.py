"""lineage.py LEDGER: rows whose cited file is newer than the row's date (the source cannot have backed the claim).

Rows: JSON lines {"id", "source": path, "date": "YYYY-MM-DD" or ISO time}. A date alone means the end of that day.
A source path is read from the folder where it runs. Missing sources are listed as "gone". Exit 1 when any row is flagged.
python lineage.py --selftest
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import tempfile
from pathlib import Path


def stale(lines: list[str], base: Path = Path(".")) -> list[str]:
    out = []
    for text in lines:
        try:
            row = json.loads(text)
            when = datetime.datetime.fromisoformat(str(row["date"]))
            src = base / str(row["source"])
        except (ValueError, KeyError, TypeError):
            continue
        if len(str(row["date"])) <= 10:
            when += datetime.timedelta(days=1)
        try:
            made = datetime.datetime.fromtimestamp(src.stat().st_mtime)
        except OSError:
            out.append(f"{row.get('id')}: {row['source']} gone")
            continue
        if made > when:
            out.append(f"{row.get('id')}: {row['source']} written {made:%Y-%m-%d %H:%M}, after the row ({row['date']})")
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    try:
        lines = Path(argv[0]).read_text(encoding="utf-8").splitlines()
    except OSError as err:
        print(f"no ledger: {err}")
        return 1
    found = stale(lines)
    print("\n".join(found) or "every cited file is older than its row")
    return 1 if found else 0


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "old.txt").write_text("x")
        (base / "new.txt").write_text("x")
        os.utime(base / "old.txt", (1_600_000_000, 1_600_000_000))
        lines = ['{"id":"ok","source":"old.txt","date":"2024-01-01"}',
                 '{"id":"late","source":"new.txt","date":"2020-01-01"}',
                 '{"id":"lost","source":"nope.txt","date":"2024-01-01"}', "junk", '{"id":"nodate","source":"old.txt"}']
        got = stale(lines, base)
        bad = []
        bad += [f"late not flagged {got}"] * (not any(g.startswith("late:") and "after the row" in g for g in got))
        bad += ["old file flagged"] * any(g.startswith("ok:") for g in got)
        bad += ["gone not said"] * (not any(g.startswith("lost:") and g.endswith("gone") for g in got))
        bad += [f"count {len(got)}"] * (len(got) != 2)
    for item in bad:
        print("  " + item)
    print("CLAIMS LINEAGE FAILED" if bad else "CLAIMS LINEAGE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
