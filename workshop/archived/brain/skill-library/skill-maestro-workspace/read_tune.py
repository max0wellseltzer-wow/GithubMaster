"""Summarise tune_v3_dev.txt: the finder line, the best 8 weight sets by top1+top3+pool on DEV, and the count."""
import re
from pathlib import Path

L = (Path(__file__).parent / "tune_v3_dev.txt").read_text(encoding="utf-8").splitlines()
print("\n".join(x for x in L if x.startswith(("TEST", "DEV", "BEST", "Traceback")) or "Error" in x))
rows = []
for line in L:
    m = re.match(r"(\{.*\}) top1 (\d+) top3 (\d+) pool (\d+)", line)
    if m:
        rows.append((int(m[2]) + int(m[3]) + int(m[4]), int(m[2]), int(m[3]), int(m[4]), m[1]))
rows.sort(reverse=True)
for r in rows[:8]:
    print(r)
print("configs", len(rows))
