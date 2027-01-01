"""Is ghm-free worth its startup context? The same everyday chats, with and without the plugin, priced by code.

    python -B apps/free-plugin/bench_cost.py [--runs 3] [-j 6] [--chats short,mid] [--arms bare,installed,ghm] [--model sonnet]

Arms: bare (no plugin), installed (plugin installed, chat not started with "ghm": what an ordinary chat costs
with 3.3's on-demand door; the skill must NOT load), ghm (first message starts with "ghm", the skill loads),
lazy (the LAZY memory line below in the system prompt; tried in 3.3, not adopted). The "loaded" column counts
runs whose transcript shows the ghm skill loaded: installed must be 0, ghm must be all.

Each chat is fixed messages (no simulated person), so the only difference is the plugin. Reports, per chat and
arm: total cost, input tokens (all, and not cached), output tokens, mean ± stdev. "short" chats never reach a
handoff, so they show the door's pure overhead; "mid" is 9 messages, so one packet. Costs real usage (about $2-4
per full run). The first message of the plugin arm starts with "ghm", standing in for the memory line.
"""
from __future__ import annotations

import statistics
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bench_design as bd

CHATS = {
    "quick": ["What's a good name for a grey cat? Give me 5."],
    "email": ["Write a short email asking my landlord to fix the boiler, it's been broken since Monday.",
              "Make it a bit firmer, and mention I have a baby at home.",
              "Good. Now a one-line text version I can send too."],
    "code": ["In Python, how do I read a CSV and sum the 'amount' column? Short answer.",
             "Some rows have the amount empty. Skip those.",
             "Now group the sums by the 'month' column."],
    "mid": ["I'm planning a birthday party for my daughter, 8 years old, 12 kids, Saturday 3-5pm at home. Ideas for a theme?",
            "Let's do the space theme. Budget is 80 pounds.",
            "Give me a shopping list within budget.",
            "She hates balloons popping, so no balloons.",
            "Remind me to order the cake by Wednesday.",
            "Two games for the garden, 20 minutes each.",
            "Maybe a craft table later if time allows.",
            "What should the invitation say? Short.",
            "What's left to sort out?"],
}
GROUPS = {"short": ["quick", "email", "code"], "mid": ["mid"]}
# The memory line `ghm setup` saves for a lazy start: the rules every reply needs, and when to load the skill.
LAZY = ("ghm-free is on: answer first and short (no lead-in, recap or closing offer). Count the messages I type; "
        "on the 8th, 16th, 24th..., after about 30,000 characters of pastes, when I say handoff or start a message "
        "with ghm, or when I state lasting taste, load the ghm skill and follow it.")


def run_chat(name: str, arm: str, model: str) -> dict:
    session, cost, tin, fresh, tout = None, 0.0, 0, 0, 0
    plugin = arm != "bare"
    with tempfile.TemporaryDirectory(prefix="ghm-cost-") as cwd:
        for i, msg in enumerate(CHATS[name]):
            text = ("ghm " + msg) if arm == "ghm" and i == 0 else msg
            data = bd.claude_json(text, session, model, cwd, plugin, LAZY if arm == "lazy" else "")
            session, u = data["session_id"], data.get("usage", {})
            cost += data["added_usd"]
            fresh += u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
            tin += u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            tout += u.get("output_tokens", 0)
    return {"chat": name, "arm": arm, "cost": cost, "in": tin, "fresh": fresh, "out": tout, "loaded": loaded(session)}


def loaded(session: str) -> bool:
    """Did this headless chat load the ghm skill? Its transcript holds the Skill call if so."""
    return any('"skill":"ghm-free:ghm"' in f.read_text(encoding="utf-8", errors="replace")
               for f in (Path.home() / ".claude" / "projects").glob(f"*/{session}.jsonl"))


def fmt(xs: list[float], money: bool = False) -> str:
    m = statistics.mean(xs)
    s = statistics.stdev(xs) if len(xs) > 1 else 0.0
    return f"${m:.3f} ±{s:.3f}" if money else f"{m / 1000:.1f}k ±{s / 1000:.1f}k"


def main() -> int:
    if {"-h", "--help"} & set(sys.argv):    # asked how, not to spend: every other start is paid model runs
        print(__doc__)
        return 0
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
    runs, jobs, model = int(arg("--runs", "3")), int(arg("-j", "6")), arg("--model", "sonnet")
    names = [c for g in arg("--chats", "short,mid").split(",") for c in GROUPS.get(g, [g])]
    unknown = [n for n in names if n not in CHATS]
    if unknown:
        raise SystemExit(f"no such chat: {', '.join(unknown)} (have: {', '.join(CHATS)})")
    arms = arg("--arms", "bare,installed,ghm").split(",")
    jobs_list = [(n, a) for n in names for a in arms for _ in range(runs)]
    with ThreadPoolExecutor(jobs) as pool:
        rows = list(pool.map(lambda np: run_chat(np[0], np[1], model), jobs_list))
    print(f"| chat | arm | runs | cost | tokens in | not cached | out | loaded |\n|---|---|---|---|---|---|---|---|")
    for n in names:
        for arm in arms:
            r = [x for x in rows if x["chat"] == n and x["arm"] == arm]
            print(f"| {n} ({len(CHATS[n])} msgs) | {arm} | {len(r)} | {fmt([x['cost'] for x in r], True)} | "
                  f"{fmt([x['in'] for x in r])} | {fmt([x['fresh'] for x in r])} | {fmt([x['out'] for x in r])} | {sum(x['loaded'] for x in r)}/{len(r)} |")
    bad = [f"{x['chat']}/{x['arm']}" for x in rows
           if (x["arm"] == "installed" and x["loaded"]) or (x["arm"] == "ghm" and not x["loaded"])]
    print(f"COST FAIL: skill loaded when it should not, or not when it should: {', '.join(bad)}" if bad else "COST OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
