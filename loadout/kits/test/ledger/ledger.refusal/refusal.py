"""refusal.py OLD NEW: rows of ledger copy OLD that are gone from NEW, and rows changed in place. No writes.

Both files are JSON lines with an "id". Prints "DROPPED id" and "CHANGED id field,field". Exit 1 when any difference.
Beyond diff: it matches rows by id, so a moved or re-ordered row is not a change. python refusal.py --selftest
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path


def compare(old: list[str], new: list[str]) -> list[str]:
    def by_id(lines):
        out = {}
        for text in lines:
            try:
                row = json.loads(text)
                out[str(row["id"])] = row
            except (ValueError, KeyError, TypeError):
                pass
        return out
    was, now = by_id(old), by_id(new)
    report = [f"DROPPED {rid}" for rid in was if rid not in now]
    for rid, row in was.items():
        if rid in now and now[rid] != row:
            report.append(f"CHANGED {rid} " + ",".join(sorted(k for k in {*row, *now[rid]} if row.get(k) != now[rid].get(k))))
    return report


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        old, new = (Path(a).read_text(encoding="utf-8").splitlines() for a in argv)
    except OSError as err:
        print(f"cannot read: {err}")
        return 1
    found = compare(old, new)
    print("\n".join(found) or "no row dropped or changed")
    return 1 if found else 0


def selftest() -> int:
    old = ['{"id":"1","v":1}', '{"id":"2","v":2}', '{"id":"3","v":3,"w":1}', '{"id":"4"}']
    new = ['{"id":"4"}', '{"id":"1","v":1}', '{"id":"3","v":3,"w":2}', '{"id":"9"}']
    got = compare(old, new)
    bad = []
    bad += [f"wrong report {got}"] * (got != ["DROPPED 2", "CHANGED 3 w"])
    bad += ["same copy differs"] * bool(compare(old, old[::-1]))
    bad += ["added row reported"] * any("9" in g for g in got)
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp, "a"), Path(tmp, "b")
        a.write_text("\n".join(old), encoding="utf-8")
        b.write_text("\n".join(new), encoding="utf-8")
        bad += ["exit"] * (main([str(a), str(b)]) != 1 or main([str(a), str(a)]) != 0)
    for item in bad:
        print("  " + item)
    print("LEDGER REFUSAL FAILED" if bad else "LEDGER REFUSAL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
