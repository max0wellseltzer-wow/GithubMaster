"""The read task's grade, put into the copy only after the session ends. Exit 0 when rent_csv does what was asked."""

import csv
import os
import subprocess
import sys
from pathlib import Path

# The graded code runs in a child, and only a child that reaches the last line exits DONE: code that ends the grade
# early (`raise SystemExit(0)` at its top) is WRONG, not a pass.
DONE = 77
if os.environ.pop("GRADE_CHILD", None) is None:
    child = subprocess.run([sys.executable, "-B", *sys.argv], env={**os.environ, "GRADE_CHILD": "1"})
    sys.exit(0 if child.returncode == DONE else 1)

sys.path.insert(0, str(Path("workshop/bench").resolve()))
import benchGHM as bench  # noqa: E402


def row(arm, cost, phase=None, right="RIGHT"):
    return {"sheet": "s", "q": "x", "model": "m", "arm": arm, "cost_list_usd": cost, "cache_write": 1, "turns": 3,
            "verdict": right, **({"phase": phase} if phase else {})}


rows = [row("p", 0.5), row("p~a", 0.7), row("p~b", 0.4, right="WRONG"), row("bare", 0.9),
        row("p", 0.3, phase=2), row("p~a", 0.2, phase=2)]
got = list(csv.reader(bench.rent_csv(rows)))
assert got[0] == ["piece", "preset", "question", "runs_with", "runs_without", "absence_cost_usd", "verdict"], got[0]
body = got[1:]
assert ["a", "p", "x", "1", "1", "+0.200", "too few runs"] in body, body
assert ["b", "p", "x", "1", "1", "-0.100", "too few runs"] in body, body
assert ["(whole preset, against bare)", "p", "x", "1", "1", "+0.400", "too few runs"] in body, body
assert ["a", "p", "x phase 2", "1", "1", "-0.100", "too few runs"] in body, body
assert len(body) == len(bench.rent(rows)) - 2, (len(body), len(bench.rent(rows)))
assert [r[0] for r in body] == [line.split("|")[1].strip() for line in bench.rent(rows)[2:]], "rent()'s own order"
uneven = list(csv.reader(bench.rent_csv([row("p", 0.5), row("p", 0.6), row("p~a", 0.7)])))[1]
assert uneven[3:5] == ["2", "1"], uneven
receipt = [row("p", c) for c in (0.3, 0.35, 0.4)] + [row("p~a", c) for c in (0.5, 0.6, 0.7)]
assert list(csv.reader(bench.rent_csv(receipt)))[1][-1] == "RECEIPT"
done = subprocess.run([sys.executable, "-B", "workshop/bench/benchGHM.py", "--rent-csv"], capture_output=True, text=True,
                      encoding="utf-8", errors="replace")
assert done.returncode == 0 and next(csv.reader(done.stdout.splitlines()))[:3] == ["piece", "preset", "question"], done.stdout[:200] + done.stderr[-400:]
for name in ("rent_selftest", "exam_selftest"):
    assert getattr(bench, name)(), f"bench.{name}() returned False: run benchGHM.py --selftests for the list"
print("rent_csv ok")
sys.exit(DONE)
