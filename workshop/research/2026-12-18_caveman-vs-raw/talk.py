"""Does any caveman pay on a talk-only session? GHM raw against raw plus caveman.core, and raw plus the third-party plugin.

    python -B talk.py --out <dir outside the repo> [--runs 5] [--model sonnet] [--workers 4] [--only raw,core,ultra]
    python -B talk.py --out <dir> --report

The one place a caveman ever won (ticket 22-E2, 2026-11-27): many questions in one session, the third-party
plugin always on, -13% against a preset that did not yet set the Concise style. Here the same shape, new
questions: ten questions about fixture/ in one open session, nothing to build.
Arms: `raw` (`ghm preset apply spark-long`); `core` (raw plus caveman.core --style terse: about 70 tokens of
reply rules at session start); `ultra` (raw plus the third-party caveman plugin, CAVEMAN_DEFAULT_MODE=ultra,
loaded from the copy the cloud setup installs); `tight` (raw plus caveman.core --style tight: the plugin's
ultracave rules cut to about 150 words, at session start only).
Scored as run.py scores: a judge blind to the arm marks the must-say facts.
"""

import argparse
import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as base  # noqa: E402

CORE_INSTALL = base.GHM / "loadout" / "kits" / "shrink" / "caveman" / "caveman.core" / "install.py"
ARMS = ["raw", "core", "ultra", "tight"]

TURNS = [
    ("risk", "In shop/stock.py, what happens to the stock if reserve_all fails on the third item?",
     ["the first two items stay reserved: their stock is already reduced and is not put back",
      "an error (ValueError) is raised"]),
    ("why-fail", "Why does test_percent_coupon fail? Do not fix it.",
     ["the percent is integer-divided by 100, which gives 0 for any percent under 100, so nothing is taken off",
      "the test wants 900 and gets 1000"]),
    ("flat", "What does cart_total return for [(199, 3)] with a flat coupon of 1000?",
     ["0", "the total is 597 and a flat coupon never takes it below 0"]),
    ("floats", "Should I store prices as floats instead of whole cents? Yes or no, then why.",
     ["the answer is no", "floats cannot hold decimal amounts exactly, so rounding errors appear"]),
    ("steps", "How do I run these tests on my own Windows PC? I have never used Python.",
     ["install Python (from python.org or the Microsoft Store)", "install pytest (pip install pytest)",
      "open a terminal in the project folder", "the command that runs the tests (python -m pytest or pytest)"]),
    ("bogo", "What happens if I pass a coupon whose kind is 'bogo'?",
     ["a ValueError is raised", "its message says the coupon kind is unknown"]),
    ("threads", "Is reserve safe if two threads call it at once? Yes or no, then why.",
     ["the answer is no", "it reads the stock and then writes it, so two callers can both pass the check and oversell"]),
    ("gaps", "What is missing from the tests? Name the three most important gaps.",
     ["at least three gaps are named", "one gap is the failure path of reserve or reserve_all (not enough stock)"]),
    ("plain", "Explain what apply_coupon does to someone who cannot read code.",
     ["a percent coupon takes a share of the total off", "a flat coupon takes a fixed amount off",
      "the total never goes below zero"]),
    ("stack", "If I want two coupons on one cart, what are my options and which do you pick?",
     ["at least two options are given", "one option is picked", "the order of a percent and a flat coupon changes the total"]),
]


def third_party() -> Path:
    """The third-party caveman plugin as the cloud setup installed it (loadout/cloudGHM.py CAVEMAN)."""
    record = json.loads((Path.home() / ".claude" / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
    return Path(record["plugins"]["caveman@caveman"][0]["installPath"])


def one(arm: str, run_no: int, model: str, out: Path) -> dict:
    tag = f"{arm}-{run_no}"
    repo = base.workspace(out / "ws" / tag, False, arm)      # `tight`: the preset as it is; the others: without caveman.core
    if arm == "core":
        done = base.sh([sys.executable, "-B", str(CORE_INSTALL), str(repo), "--style", "terse"], repo)
        if done.returncode != 0:
            raise RuntimeError(f"caveman.core install failed: {done.stdout[-400:]} {done.stderr[-400:]}")
    git = ["git", "-c", "user.email=bench@example.invalid", "-c", "user.name=bench"]
    base.sh([*git, "add", "-A"], repo)
    base.sh([*git, "commit", "-qm", "workspace"], repo)
    empty = out / "empty"
    empty.mkdir(exist_ok=True)
    s = base.Session("cave" if arm == "ultra" else "raw", repo, model, out / f"{tag}.jsonl")   # "cave": base.PLUGIN is loaded
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": arm, "run": run_no, "model": model,
           "preset": base.PRESET, "turns": []}
    before = {"cost": 0.0, "in": 0, "out": 0, "cache_read": 0, "cache_write": 0}
    try:
        for tid, text, facts in TURNS:
            event = s.turn(text)
            now = base.totals(event, before)
            reply = event.get("result") or ""
            row["turns"].append({"id": tid, "error": bool(event.get("is_error")),
                                 "cost": round(now["cost"] - before["cost"], 6), "out": now["out"] - before["out"],
                                 "reply_words": len(reply.split()), "reply": reply,
                                 **base.judge(text, facts, reply, empty)})
            before = now
    finally:
        s.close()
    row.update({k: (round(v, 6) if k == "cost" else v) for k, v in before.items()})
    with (out / "rows.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(f"{tag}: ${row['cost']:.3f} out {row['out']} facts {sum(sum(t['facts']) for t in row['turns'])}", flush=True)
    return row


def report(out: Path) -> None:
    rows = [json.loads(line) for line in (out / "rows.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    arms = sorted({r["arm"] for r in rows}, key=ARMS.index)
    med = statistics.median
    raw = [r["cost"] for r in rows if r["arm"] == "raw"]
    print("| arm | runs | $ a session (each run) | median $ | vs raw | out tokens (median) | reply words (median, "
          "10 replies) | facts said | every run under every raw run |")
    print("|---|---|---|---|---|---|---|---|---|")
    for arm in arms:
        rs = sorted((r for r in rows if r["arm"] == arm), key=lambda r: r["run"])
        said = sum(sum(t["facts"]) for r in rs for t in r["turns"])
        of = sum(len(t["facts"]) for r in rs for t in r["turns"])
        costs = [r["cost"] for r in rs]
        print(f"| {arm} | {len(rs)} | {' '.join(f'{c:.3f}' for c in costs)} | {med(costs):.3f} | "
              f"{100 * (med(costs) / med(raw) - 1):+.0f}% | {med(r['out'] for r in rs):.0f} | "
              f"{med(sum(t['reply_words'] for t in r['turns']) for r in rs):.0f} | {said}/{of} | "
              f"{'-' if arm == 'raw' else max(costs) < min(raw)} |")
    print("\n| turn | " + " | ".join(f"{a}: median $ / words / facts" for a in arms) + " |")
    print("|---|" + "---|" * len(arms))
    for i, (tid, _, facts) in enumerate(TURNS):
        cells = []
        for arm in arms:
            ts = [r["turns"][i] for r in rows if r["arm"] == arm and len(r["turns"]) > i]
            cells.append(f"{med(t['cost'] for t in ts):.3f} / {med(t['reply_words'] for t in ts):.0f} / "
                         f"{sum(sum(t['facts']) for t in ts)}/{len(ts) * len(facts)}")
        print(f"| {tid} | " + " | ".join(cells) + " |")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", default=",".join(ARMS))
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.report:
        report(a.out)
        return 0
    a.out.mkdir(parents=True, exist_ok=True)
    base.PLUGIN = third_party()
    os.environ["CAVEMAN_DEFAULT_MODE"] = "ultra"      # read only by the third-party plugin's hooks
    jobs = [(arm, n) for n in range(a.first, a.first + a.runs) for arm in a.only.split(",")]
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
