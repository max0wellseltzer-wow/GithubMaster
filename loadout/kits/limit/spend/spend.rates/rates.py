"""rates.py check [rates.json]: exit 0 when the file's "date" is at most 30 days old, 1 when older, missing or unreadable.

    python -S -B .claude/hooks/rates.py check [path]      default path: .claude/rates.json
    python rates.py --selftest

Card 132 (spend.rates; bred: budget.price x cohere-cost-governor, grafting). No price is hard-coded here: prices live
in a dated rates.json {"date": "YYYY-MM-DD", "rates": {...}} that Max keeps; this only says whether it is stale
(prints "rates.json is N days old (limit 30)"). budget.price uses its own price table and does not check a date.
Stdlib only. Cost every session: 0 at start; one script run when called. Measured: not measured.
"""

from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

LIMIT = 30


def age(path: Path, today: datetime.date | None = None) -> int | None:
    """Days since the file's "date", or None when it has none or cannot be read."""
    try:
        stamp = datetime.date.fromisoformat(str(json.loads(path.read_text(encoding="utf-8-sig"))["date"]))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return ((today or datetime.date.today()) - stamp).days


def main(argv: list[str], today: datetime.date | None = None) -> int:
    path = Path(argv[1]) if argv[1:2] else Path(".claude") / "rates.json"
    days = age(path, today)
    if days is None:
        print(f"{path}: no readable file with a date field")
        return 1
    print(f"{path} is {days} days old (limit {LIMIT})")
    return 1 if days > LIMIT else 0


def selftest() -> int:
    import tempfile
    here = Path(tempfile.mkdtemp()) / "rates.json"
    today = datetime.date(2026, 11, 30)
    put = lambda back: here.write_text(json.dumps({"date": (today - datetime.timedelta(days=back)).isoformat()}), encoding="utf-8")
    bad = []
    for back, want in ((0, 0), (30, 0), (31, 1)):
        put(back)
        bad += [f"{back} days old should exit {want}"] * (main(["check", str(here)], today) != want)
    here.write_text("not json", encoding="utf-8")
    bad += ["unreadable file exited 0"] * (main(["check", str(here)], today) != 1)
    bad += ["missing file exited 0"] * (main(["check", str(here) + "x"], today) != 1)
    for item in bad:
        print("  " + item)
    print("spend.rates FAILED" if bad else "spend.rates OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main(sys.argv[1:]))
