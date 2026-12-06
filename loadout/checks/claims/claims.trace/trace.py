"""trace.py ID [LEDGER]: from one wrong claim, every later claim that leans on it, breadth first, with depth. No writes.

Ledger rows: JSON lines in config/claims.jsonl, {"id", "claim", "cites": [ids], ...}. Prints "depth id claim".
Exit 1 when the id is not in the ledger. python trace.py --selftest
"""

from __future__ import annotations

import json
import sys
import tempfile
from collections import deque
from pathlib import Path


def dependents(lines: list[str], start: str) -> list[tuple[int, str, str]]:
    """(depth, id, claim) of every row that cites `start`, directly or through other rows."""
    table = {}
    for text in lines:
        try:
            row = json.loads(text)
            table[str(row["id"])] = row
        except (ValueError, KeyError, TypeError):
            continue
    seen, found, queue = {start}, [], deque([(start, 0)])
    while queue:
        here, depth = queue.popleft()
        for rid, row in table.items():
            if rid not in seen and here in map(str, row.get("cites") or []):
                seen.add(rid)
                found.append((depth + 1, rid, str(row.get("claim", ""))[:80]))
                queue.append((rid, depth + 1))
    return found


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    path = Path(argv[1] if len(argv) > 1 else "config/claims.jsonl")
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as err:
        print(f"no ledger: {err}")
        return 1
    if f'"{argv[0]}"' not in "\n".join(lines):
        print(f"{argv[0]}: not in {path}")
        return 1
    found = dependents(lines, argv[0])
    for depth, rid, claim in found:
        print(f"{depth} {rid} {claim}")
    print(f"{len(found)} later claim(s) lean on {argv[0]}")
    return 0


def selftest() -> int:
    chain = ['{"id":"a","claim":"root"}', '{"id":"b","claim":"from a","cites":["a"]}', "not json",
             '{"id":"c","claim":"from b","cites":["b"]}', '{"id":"d","claim":"from a and c","cites":["a","c"]}',
             '{"id":"e","claim":"alone","cites":[]}', '{"id":"f","claim":"cycle","cites":["f","c"]}']
    got = dependents(chain, "a")
    bad = []
    bad += [f"wrong set {got}"] * ({g[1] for g in got} != {"b", "c", "d", "f"})
    bad += ["wrong depth"] * ({g[1]: g[0] for g in got} != {"b": 1, "d": 1, "c": 2, "f": 3})
    bad += ["leaf has dependents"] * bool(dependents(chain, "e"))
    with tempfile.TemporaryDirectory() as tmp:
        ledger = Path(tmp) / "l.jsonl"
        ledger.write_text("\n".join(chain), encoding="utf-8")
        bad += ["missing id exits 0"] * (main(["zzz", str(ledger)]) != 1)
        bad += ["real id exits non-0"] * (main(["a", str(ledger)]) != 0)
    for item in bad:
        print("  " + item)
    print("CLAIMS TRACE FAILED" if bad else "CLAIMS TRACE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
