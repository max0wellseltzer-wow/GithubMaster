"""Ticket 22: tally reader_exam.py rows (E1) or chain_exam.py rows (E2) from usage.txt, as 21-e3's table.

    python cave_tally.py --model sonnet [--since 2026-11-25] [--chain] [--usage FILE]

E1, per arm against plain: marks summed over runs; output and cost per answered question as the mean of the
per-task ratios to plain's mean; "beyond" = tasks where the arm's mean answered cost is outside plain's own
min-max range for that task (costlier or cheaper). E2: one row per session; totals per arm, median and range.
Reads only rows with resume_fix (costed right).
"""

import argparse
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
USAGE = HERE.parents[3] / "bench" / "usage.txt"


def rows(path: Path, model: str, since: str, chain: bool) -> list[dict]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("{"):
            continue
        r = json.loads(line)
        if (r.get("resume_fix") and r.get("model") == model and r.get("t", "") >= since
                and (r.get("q") == "chain8") == chain and str(r.get("sheet", "")).startswith(("reader-exam", "chain"))):
            out.append(r)
    return out


def e1(rs: list[dict]) -> list[str]:
    by = defaultdict(lambda: defaultdict(list))
    for r in rs:
        by[r["arm"]][r["q"]].append(r)
    plain = by["plain"]
    lines = ["| arm | runs | must | plain words | p1+p2 | out t1 vs plain | $ t1 vs plain | follow-ups/run | answered | "
             "$ answered vs plain | tasks beyond plain's range (cheaper/costlier) |", "|---" * 11 + "|"]
    for arm in ["plain"] + sorted(a for a in by if a != "plain"):
        tasks = by[arm]
        allr = [r for q in tasks.values() for r in q]
        m = lambda k: sum(int((r["marks"] or {}).get(k, 0) or 0) for r in allr)
        ratio = lambda key: st.mean(st.mean(r[key] for r in tasks[q]) / st.mean(p[key] for p in plain[q]) - 1
                                    for q in tasks if q in plain)
        cheap = sum(st.mean(r["answered_cost_usd"] for r in tasks[q]) < min(p["answered_cost_usd"] for p in plain[q])
                    for q in tasks if q in plain)
        dear = sum(st.mean(r["answered_cost_usd"] for r in tasks[q]) > max(p["answered_cost_usd"] for p in plain[q])
                   for q in tasks if q in plain)
        n = len(allr)
        lines.append(f"| {arm} | {n} | {m('must')}/{n} | {m('plain')}/{n} | {m('p1') + m('p2')}/{2 * n} | "
                     f"{ratio('out'):+.0%} | {ratio('cost_list_usd'):+.0%} | "
                     f"{st.mean(r['followups'] for r in allr):.2f} | {sum(r['answered'] for r in allr)}/{n} | "
                     f"{ratio('answered_cost_usd'):+.0%} | {cheap}/{dear} of {len(tasks)} |")
    return lines


def e2(rs: list[dict]) -> list[str]:
    by = defaultdict(list)
    for r in rs:
        by[r["arm"]].append(r)
    base = st.median(r["cost_list_usd"] for r in by["plain"]) if by["plain"] else None
    lines = ["| arm | runs ($) | median | vs plain | out (median) | must /8 per run | p1+p2 /16 | plain words /8 |",
             "|---" * 8 + "|"]
    for arm in ["plain"] + sorted(a for a in by if a != "plain"):
        got = by[arm]
        med = st.median(r["cost_list_usd"] for r in got)
        lines.append(f"| {arm} | {' '.join(format(r['cost_list_usd'], '.3f') for r in got)} | {med:.3f} | "
                     f"{(med / base - 1) if base else 0:+.0%} | {st.median(r['out'] for r in got):.0f} | "
                     f"{' '.join(str(r['marks']['must']) for r in got)} | "
                     f"{' '.join(str(r['marks']['p1'] + r['marks']['p2']) for r in got)} | "
                     f"{' '.join(str(r['marks']['plain']) for r in got)} |")
    return lines


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--since", default="2026-11-25")
    ap.add_argument("--chain", action="store_true")
    ap.add_argument("--usage", type=Path, default=USAGE)
    a = ap.parse_args()
    got = rows(a.usage, a.model, a.since, a.chain)
    print("\n".join(e2(got) if a.chain else e1(got)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
