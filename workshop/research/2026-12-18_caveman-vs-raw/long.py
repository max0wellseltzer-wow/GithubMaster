"""Do the tight rules hold over a long session? GHM raw against raw plus caveman.core --style tight, 30 turns.

    python -B long.py --out <dir outside the repo> [--runs 3] [--model sonnet] [--workers 6]
    python -B long.py --out <dir> --report

Ticket 22 found a rule given once inside a user turn fades by reply 4. tight is given at session start; talk.py
showed it holds for ten replies. Here thirty: talk.py's ten questions, then twenty more about the same code.
No judge: what is measured is cost and reply words by third of the session (replies 1-10, 11-20, 21-30), and
whether the two "how do I" replies (turn 5 and turn 26) still come as numbered steps.
"""

import argparse
import json
import re
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as base  # noqa: E402
import talk  # noqa: E402

MORE = [
    "What does line_total do with a negative quantity?",
    "Is a quantity of zero allowed in line_total? What comes back?",
    "What would you rename in shop/pricing.py, if anything?",
    "Why are prices kept as integers here?",
    "What is the largest risk in reserve_all for a real shop?",
    "Should reserve return the new stock level? Yes or no, then why.",
    "What happens if stock holds a sku with a negative number?",
    "Which function would you test first if you had ten minutes?",
    "Does apply_coupon change the coupon dict it is given?",
    "What does cart_total return for an empty list of lines?",
    "Is a 100 percent coupon handled right once the bug is fixed?",
    "What does a percent coupon of 150 do once the bug is fixed?",
    "Would type hints catch the coupon bug? Yes or no, then why.",
    "What is the difference between a unit test and an integration test, for this code?",
    "Should the coupon be a class instead of a dict? Yes or no, then why.",
    "How do I add a new coupon kind, say 'shipping'? I want to do it myself.",
    "What logging would you add to reserve_all?",
    "Is there dead code in this repo?",
    "What would break if two orders were reserved from two processes?",
    "In one paragraph: is this code ready for a real shop?",
]
TURNS = [text for _, text, _ in talk.TURNS] + MORE
STEPS_AT = (4, 25)                      # the two "how do I" turns, counted from 0
NUMBERED = re.compile(r"^\s*\d+[.)]\s", re.M)


def one(arm: str, run_no: int, model: str, out: Path) -> dict:
    tag = f"{arm}-{run_no}"
    repo = base.workspace(out / "ws" / tag, True, arm)
    s = base.Session("raw", repo, model, out / f"{tag}.jsonl")
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": arm, "run": run_no, "model": model,
           "preset": base.PRESET, "turns": []}
    before = {"cost": 0.0, "in": 0, "out": 0, "cache_read": 0, "cache_write": 0}
    try:
        for text in TURNS:
            event = s.turn(text)
            now = base.totals(event, before)
            reply = event.get("result") or ""
            row["turns"].append({"error": bool(event.get("is_error")), "cost": round(now["cost"] - before["cost"], 6),
                                 "out": now["out"] - before["out"], "reply_words": len(reply.split()),
                                 "numbered": len(NUMBERED.findall(reply)), "reply": reply})
            before = now
    finally:
        s.close()
    row.update({k: (round(v, 6) if k == "cost" else v) for k, v in before.items()})
    with (out / "rows.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(f"{tag}: ${row['cost']:.3f} out {row['out']} turns {len(row['turns'])}", flush=True)
    return row


def report(out: Path) -> None:
    rows = [json.loads(line) for line in (out / "rows.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    med = statistics.median
    raw = [r["cost"] for r in rows if r["arm"] == "raw"]
    print("| arm | runs | $ a session (each run) | median $ | vs raw | words, replies 1-10 | 11-20 | 21-30 | "
          "numbered steps at turn 5 / 26 | errors |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for arm in ("raw", "tight"):
        rs = sorted((r for r in rows if r["arm"] == arm), key=lambda r: r["run"])
        if not rs:
            continue
        costs = [r["cost"] for r in rs]
        thirds = [med(sum(t["reply_words"] for t in r["turns"][a:a + 10]) for r in rs) for a in (0, 10, 20)]
        steps = " / ".join(f"{sum(len(r['turns']) > i and r['turns'][i]['numbered'] >= 3 for r in rs)}/{len(rs)}" for i in STEPS_AT)
        print(f"| {arm} | {len(rs)} | {' '.join(f'{c:.3f}' for c in costs)} | {med(costs):.3f} | "
              f"{100 * (med(costs) / med(raw) - 1):+.0f}% | {thirds[0]:.0f} | {thirds[1]:.0f} | {thirds[2]:.0f} | {steps} | "
              f"{sum(t['error'] for r in rs for t in r['turns'])} |")
    tight = [r["cost"] for r in rows if r["arm"] == "tight"]
    if raw and tight:
        print(f"\nEvery tight run under every raw run: {max(tight) < min(raw)}.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.report:
        report(a.out)
        return 0
    a.out.mkdir(parents=True, exist_ok=True)
    jobs = [(arm, n) for n in range(1, a.runs + 1) for arm in ("raw", "tight")]
    with ThreadPoolExecutor(a.workers) as pool:
        for f in [pool.submit(one, arm, n, a.model, a.out) for arm, n in jobs]:
            try:
                f.result()
            except Exception as e:
                print(f"RUN FAILED: {e!r}", flush=True)
    report(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
