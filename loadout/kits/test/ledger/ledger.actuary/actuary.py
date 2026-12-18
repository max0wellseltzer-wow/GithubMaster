"""actuary.py KIND [LEDGER]: how often claims of this kind held: held/total for the kind and the 2 nearest kinds.

Tries rows: JSON lines in config/tries.jsonl, {"kind": str, "held": bool}. Nearest kind by spelling (difflib).
Under 20 rows of a kind it says "thin". Reads only. python actuary.py --selftest
"""

from __future__ import annotations

import difflib
import json
import sys
import tempfile
from pathlib import Path


def rates(lines: list[str], kind: str) -> list[tuple[str, int, int]]:
    """[(kind, held, total)] for `kind` first, then the two nearest kinds."""
    tally: dict[str, list[int]] = {}
    for text in lines:
        try:
            row = json.loads(text)
            slot = tally.setdefault(str(row["kind"]), [0, 0])
            slot[0] += bool(row["held"])
            slot[1] += 1
        except (ValueError, KeyError, TypeError):
            continue
    near = difflib.get_close_matches(kind, [k for k in tally if k != kind], n=2, cutoff=0.0)
    return [(k, *tally[k]) for k in [kind, *near] if k in tally]


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    try:
        lines = Path(argv[1] if len(argv) > 1 else "config/tries.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError as err:
        print(f"no tries: {err}")
        return 1
    got = rates(lines, argv[0])
    if not got or got[0][0] != argv[0]:
        print(f"{argv[0]}: no rows")
    for k, held, total in got:
        print(f"{k}: {held}/{total} held ({100 * held // total}%)" + ("  thin: under 20 rows" if total < 20 else ""))
    return 0


def selftest() -> int:
    rows = ([{"kind": "perf", "held": i % 4 != 0} for i in range(20)] + [{"kind": "perf-ci", "held": False}] * 3
            + [{"kind": "docs", "held": True}] * 2 + [{"kind": "zzz", "held": True}])
    lines = [json.dumps(r) for r in rows] + ["garbage", '{"kind": "perf"}']
    got = rates(lines, "perf")
    bad = []
    bad += [f"perf rate {got[0]}"] * (got[0] != ("perf", 15, 20))
    bad += [f"nearest wrong {got}"] * (len(got) != 3 or got[1][0] != "perf-ci" or got[1][1:] != (0, 3))
    bad += ["unknown kind has a rate"] * (rates(lines, "nope")[0][0] == "nope")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "t.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        bad += ["exit"] * (main(["perf", str(path)]) != 0 or main(["perf", tmp + "/none"]) != 1)
    for item in bad:
        print("  " + item)
    print("LEDGER ACTUARY FAILED" if bad else "LEDGER ACTUARY OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
