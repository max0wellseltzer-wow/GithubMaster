"""Tally ticket 21-e1 from workshop/bench/usage.txt: per arm, session 1 and 2 cost, NET over both, correctness.

    python tally.py
"""
import json
import statistics
import sys
from pathlib import Path

HARNESS = sys.argv[1] if len(sys.argv) > 1 else "private-tmp"
USAGE = Path(__file__).resolve().parents[4] / "bench" / "usage.txt"
rows = [json.loads(line) for line in USAGE.read_text(encoding="utf-8").splitlines() if line.strip()]
rows = [r for r in rows if r.get("sheet") == "two-session-carry (21-e1)" and r.get("harness") == HARNESS]
runs: dict = {}
for one, two in zip(rows[::2], rows[1::2]):
    assert one["phase"] == 1 and two["phase"] == 2 and one["arm"] == two["arm"]
    runs.setdefault(one["arm"], []).append((one, two))
cost = lambda r: float(r.get("cost_list_usd") or 0)  # noqa: E731
base = statistics.mean(cost(a) for a, _ in runs.get("nothing", [])) if "nothing" in runs else 0
print("| arm | runs | s1 $ (extra vs nothing) | s2 $ | NET $ (range) | planted /4 | derived /3 | s2 cache read k | s2 out k | s2 turns | memory left |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for arm, pairs in runs.items():
    s1 = [cost(a) for a, _ in pairs]
    s2 = [cost(b) for _, b in pairs]
    net = [x + y for x, y in zip(s1, s2)]
    planted = [sum(b["grade"]["planted"].values()) for _, b in pairs]
    derived = [sum(b["grade"]["derived"].values()) for _, b in pairs]
    m = statistics.mean
    left = "; ".join(",".join(f"{k}={v}" for k, v in a["memory_left"].items()) or "-" for a, _ in pairs)
    print(f"| {arm} | {len(pairs)} | {m(s1):.3f} ({m(s1) - base:+.3f}) | {m(s2):.3f} | {m(net):.3f} ({min(net):.3f}-{max(net):.3f}) | "
          f"{'/'.join(map(str, planted))} | {'/'.join(map(str, derived))} | {m(b['cache_read'] for _, b in pairs) / 1000:.0f} | "
          f"{m(b['out'] for _, b in pairs) / 1000:.1f} | {m(b['turns'] or 0 for _, b in pairs):.0f} | {left[:120]} |")
print(f"spent ${sum(cost(r) for r in rows):.2f} on {len(rows)} sessions")
