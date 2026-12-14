"""recall.recency: does the index show new notes over old ones that matter? Shares of new notes at the top, against the whole.

    python .claude/hooks/recency.py <index.tsv>      three lines: top 20, cited 3 or more times, whole index
    python -B recency.py --selftest

Card 204, bred from memory.tiers x recency-bias-in-memory (heterosis: tiers rank by use; the bias test shows when new
notes crowd out old true ones).
Why: an index that ranks by recency lets a day-old note push a year-old true one out of the first lines; the share
of new notes at the top, set against their share of the whole index and of the notes cited 3 or more times, shows
whether that happens. The index is a TSV file, one note a line, in rank order (first line = top): "date<TAB>cites<TAB>text",
date as YYYY-MM-DD, cites a whole number. "New" means dated within the last 7 days of today. Read only; prints nothing for
an empty index. Cost every session: 0 at start; script on demand. Measured: not measured (the floor is none; the kill test,
the top-20 share within 10 points of the whole-index share, is what the three lines let a reader judge). Standard library only.
"""

import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

NEW_DAYS, TOP, CITED = 7, 20, 3


def rows(path: Path) -> list:
    """[(date, cites, text)] in rank order; malformed lines are skipped."""
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        try:
            out.append((date.fromisoformat(parts[0].strip()), int(parts[1]), parts[2]))
        except ValueError:
            continue
    return out


def share(group: list, today: date) -> tuple:
    """(new notes, all notes) in the group, new meaning dated within NEW_DAYS of today."""
    cutoff = today - timedelta(days=NEW_DAYS)
    return sum(1 for day, _cites, _text in group if day >= cutoff), len(group)


def report(index: list, today: date) -> list:
    if not index:
        return []
    top, cited = share(index[:TOP], today), share([row for row in index if row[1] >= CITED], today)
    whole = share(index, today)
    return [f"top {TOP}: {top[0]}/{top[1]} = {top[0] / top[1]:.2f} from the last {NEW_DAYS} days",
            f"cited {CITED}+: {cited[0]}/{cited[1]} = {cited[0] / cited[1] if cited[1] else 0:.2f} from the last {NEW_DAYS} days",
            f"whole index: {whole[0]}/{whole[1]} = {whole[0] / whole[1]:.2f} from the last {NEW_DAYS} days"]


def selftest() -> int:
    bad = []
    today = date.today()
    fresh, old = (today - timedelta(days=1)).isoformat(), (today - timedelta(days=100)).isoformat()
    with tempfile.TemporaryDirectory() as tmp:
        index = Path(tmp) / "index.tsv"
        lines = [f"{fresh}\t0\tnew {i}" for i in range(16)] + [f"{old}\t4\told true {i}" for i in range(4)]
        lines += [f"{fresh}\t0\trest {i}" for i in range(20)]
        index.write_text("\n".join(lines) + "\n", encoding="utf-8")
        got = report(rows(index), today)
        bad += [f"top share not 16/20: {got[:1]}"] * (not got or not got[0].startswith(f"top {TOP}: 16/20 "))
        bad += [f"cited 3+ share not 0/4: {got[1:2]}"] * (len(got) < 2 or not got[1].startswith("cited 3+: 0/4 "))
        bad += [f"whole index not 36/40: {got[2:3]}"] * (len(got) < 3 or not got[2].startswith("whole index: 36/40 "))
        empty = Path(tmp) / "empty.tsv"
        empty.write_text("", encoding="utf-8")
        bad += ["an empty index printed lines"] * bool(report(rows(empty), today))
    for item in bad:
        print("  " + item)
    print("recall.recency FAILED" if bad else "recall.recency OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for line in report(rows(Path(sys.argv[1])), date.today()):
        print(line)
