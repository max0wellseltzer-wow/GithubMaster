"""table - lace-6 results: per arm, style and size, how often right and what it cost.

    python -I -B table.py [rows-small.jsonl rows-big.jsonl rows-agentic.jsonl]
    python -I -B table.py --selftest
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ["rows-small.jsonl", "rows-big.jsonl", "rows-agentic.jsonl"]


def parts(fixture: str) -> tuple[str, str, int]:
    m = re.fullmatch(r"(.+)-(pad|lure)-(\d+)k", fixture)
    if not m:
        raise ValueError(fixture)
    return m.group(1), m.group(2), int(m.group(3))


def load(paths: list[Path]) -> list[dict]:
    return [json.loads(line) for p in paths for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def table(rows: list[dict]) -> str:
    cells: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        if "error" in r:
            continue
        _, style, kb = parts(r["fixture"])
        cells[(style, kb, r["arm"])].append(r)
    out = ["| style | KB | arm | runs | right | mean $ | $ per right | median bytes sent | median s |", "|---" * 9 + "|"]
    for style, kb, arm in sorted(cells, key=lambda k: (k[0], k[1], k[2])):
        rs = cells[(style, kb, arm)]
        right = sum(bool(r.get("right")) for r in rs)
        usd = sum(r.get("usd") or 0 for r in rs)
        per = f"{usd / right:.4f}" if right else "-"
        sent = statistics.median([r.get("sent_bytes") or 0 for r in rs])
        secs = statistics.median([r.get("seconds") or 0 for r in rs])
        out.append(f"| {style} | {kb} | {arm} | {len(rs)} | {right}/{len(rs)} | {usd / len(rs):.4f} | {per} | "
                   f"{sent:,.0f} | {secs:.1f} |")
    by: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
    for r in rows:
        if "error" not in r:
            base, style, _ = parts(r["fixture"])
            by[(base, style, r["arm"])][0] += bool(r.get("right"))
            by[(base, style, r["arm"])][1] += 1
    out += ["", "| fixture | style | arm | right |", "|---|---|---|---|"]
    out += [f"| {b} | {s} | {a} | {v[0]}/{v[1]} |" for (b, s, a), v in sorted(by.items())]
    errs = [r for r in rows if "error" in r]
    if errs:
        out.append(f"\n{len(errs)} runs failed")
    return "\n".join(out)


def selftest() -> int:
    bad = []
    bad += ["parts"] if parts("fx-deep-lure-480k") != ("fx-deep", "lure", 480) else []
    rows = [{"arm": "lean", "fixture": "fx-deep-pad-20k", "right": True, "usd": 0.002},
            {"arm": "lean", "fixture": "fx-deep-pad-20k", "right": False, "usd": 0.004},
            {"arm": "wide", "fixture": "fx-deep-pad-20k", "error": "x"}]
    t = table(rows)
    bad += ["cell"] if "| pad | 20 | lean | 2 | 1/2 | 0.0030 | 0.0060 |" not in t else []
    bad += ["errors"] if "1 runs failed" not in t else []
    print("table selftest:", "PASS" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    print(table(load([Path(a) for a in argv] or [HERE / f for f in FILES])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
