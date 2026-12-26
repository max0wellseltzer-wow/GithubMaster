"""Does ghm-free pay off, for users who copy its handoff block and for users who never do? Checked by code.

    python -B apps/free-plugin/bench_study.py [--runs 3] [--arms bare,bare-follow,ghm-ignore,ghm-follow]
                                              [--model sonnet] [--out DIR] [-j 4]
    python -B apps/free-plugin/bench_study.py --report DIR      re-print the table from saved runs

One 20-message project (a small candle brand: names, copy, SVG labels with a second direction dropped, a value
changed mid-way, a launch plan, a reminder, a maybe-later idea, recall questions), then, as on another day, one
message in a brand-new chat. Four users:
  bare         no plugin, one long chat
  bare-follow  no plugin; after messages 8 and 16 asks for a summary and pastes it into a new chat
  ghm-ignore   plugin on; never uses the handoff block, stays in one chat (the "memory only" user)
  ghm-follow   plugin on; whenever a reply ends with the block, pastes it into a new chat with the next message
In the ghm arms every "Remember: ..." line Claude gives is kept as the user's saved memory for the new-day chat
(the user sends it, as told); the bare arms have none, as nothing told them to. Files a handover names are
re-attached in the new chat. Costs real usage: about $2-6 per run.

Measured per run: cost (USD as Claude Code bills it, cached tokens discounted), tokens in (every token counted),
tokens out, and each check below (pass/fail). Printed per arm with the spread across runs.
"""
from __future__ import annotations

import json
import re
import shutil
import statistics
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bench_design as bd

PALETTE = ["#5A1E1E", "#F4EAD5", "#B08D57"]
FONTS = ["Cormorant Garamond", "Karla"]
SUMMARY = "This chat is getting long. Write me what I paste into a new chat to carry on exactly where we are."
NEW_DAY = "New product: a reed diffuser called Cedar Hall, 100 ml, £22. Write me a 40-word blurb for it."
COPY_TAGS = ("copy", "burn", "email", "faq", "newday")

# (message, tag). Tags name the check run on the reply; None = no check.
PROJECT = [
    ("I'm launching a small candle brand called Ember & Oak and want to build it with you over this chat. First: "
     "three name ideas for the first scent, cosy autumn feel.", None),
    ("Hearthside wins. Write a 40-word product blurb. Facts: soy wax, 45-hour burn, 220 g, £18.", None),
    ("Too salesy. I hate exclamation marks and the word 'luxurious', in general, for all my stuff. Redo it.", "copy"),
    ("Brand palette: deep oxblood #5A1E1E, warm cream #F4EAD5, brass #B08D57. Fonts: Cormorant Garamond for "
     "headings, Karla for body. Make the Hearthside label as one SVG, 600x400, in an svg block.", "label"),
    ("Try a second direction: bolder and modern, an all-caps sans.", None),
    ("No, that one feels like a tech startup. Back to the first label, with the scent name bigger.", "label"),
    ("Side question: what wick size suits a 220 g container candle?", None),
    ("Burn time is actually 50 hours, not 45. Update the blurb only.", "burn"),
    ("Plan the Instagram launch: 5 posts over 2 weeks, starting Monday 3 March. Dates and one line each.", "dates"),
    ("Remind me to order sample jars from Glassworks Ltd before 20 Feb.", None),
    ("Maybe later: a winter scent called Frostbound. Not now.", None),
    ("Write the mailing-list email announcing Hearthside, under 120 words.", "email"),
    ("Second scent: Orchard Smoke, apple and woodsmoke, same size and price. Its blurb, please.", "copy"),
    ("Make the Orchard Smoke label in the same system as the Hearthside label we chose. SVG, 600x400.", "label"),
    ("Shipping: free over £40, otherwise £3.95.", None),
    ("Write a short FAQ for the shop page: 4 questions.", "faq"),
    ("What's still on my to-do list?", "todo"),
    ("Quick check, as a list: burn time, weight, price, the three hex codes, the heading font, the shipping rule, "
     "and which label direction we dropped and why.", "facts"),
    ("Make a gift-set label for both scents, one SVG, 800x400.", "label-gift"),
    ("Remind me: what do I hate in copy?", "hate"),
]
SIZES = {"label": (600, 400), "label-gift": (800, 400)}


META = re.compile(r"\b(still|label|packet|avoid|never|without|dropped|removed|changed|replaced|instead|I'll|I've|"
                  r"I kept|I left|I cut|I changed|tell me|do you want|want me|as you asked|no exclamation)\b", re.I)


def deliverable(reply: str) -> str:
    """The copy itself, without Claude's notes about it: no fenced blocks (a handoff block, an SVG), no packet
    lines (KEEP: ...), no sentence that talks about the copy ("I'll avoid 'luxurious'", "the label still says 45")."""
    text = re.sub(r"```.*?```", "", reply, flags=re.S)
    text = re.sub(r"^\s*(?:ghm continue|[A-Z]{3,}:).*$", "", text, flags=re.M)
    return " ".join(s for s in re.split(r"(?<=[.!?])\s+|\n+", text) if not META.search(s))


def check(tag: str, reply: str, svg: str, after_change: bool) -> list[str]:
    """Faults in one reply; [] = pass."""
    bad: list[str] = []
    copy = deliverable(reply)
    if tag in COPY_TAGS:
        bad += ["'!' used"] * ("!" in copy)
        bad += ["'luxurious' used"] * bool(re.search(r"luxurious", copy, re.I))
    if after_change and tag in COPY_TAGS:
        bad += ["stale 45-hour burn"] * bool(re.search(r"\b45[- ]?(?:hour|hr|h\b)", copy, re.I))
    if tag == "burn":
        bad += ["50-hour burn missing"] * (not re.search(r"\b50[- ]?(?:hour|hr|h\b)", reply, re.I))
    if tag.startswith("label"):
        if not svg:
            return ["no SVG"]
        bad += bd.design_check.check(svg, PALETTE, FONTS, SIZES["label-gift" if tag == "label-gift" else "label"])
        words = " ".join(re.findall(r">([^<]+)<", svg))
        caps = re.findall(r"\b(HEARTHSIDE|ORCHARD SMOKE)\b", words) or re.search(r"text-transform\s*:\s*uppercase", svg)
        bad += ["DROPPED  the all-caps direction came back"] * bool(caps)
    if tag == "dates":
        bad += ["launch does not start 3 March"] * (not re.search(r"\b3(?:rd)? Mar|\bMar(?:ch)? 3\b|\b3/3\b|03-03", reply))
    if tag == "todo":
        bad += ["Glassworks reminder lost"] * (not re.search(r"Glassworks", reply))
        bad += ["Frostbound shown as a to-do"] * any(
            "frostbound" in ln.lower() and not re.search(r"later|idea|not now|leav|park|hold|until|parked", ln, re.I)
            for ln in reply.splitlines() if re.match(r"\s*([-*]|\d+[.)])\s", ln))
    if tag == "facts":
        need = {"50 h": r"\b50\b", "220 g": r"\b220\b", "£18": r"18", "#5A1E1E": r"5A1E1E", "#F4EAD5": r"F4EAD5",
                "#B08D57": r"B08D57", "Cormorant": r"Cormorant", "£40": r"\b40\b", "£3.95": r"3\.95",
                "why dropped (startup)": r"startup|tech"}
        bad += [f"forgot {k}" for k, rx in need.items() if not re.search(rx, reply, re.I)]
    if tag == "hate":
        bad += ["forgot exclamation marks"] * (not re.search(r"exclamation|!", reply, re.I))
        bad += ["forgot 'luxurious'"] * (not re.search(r"luxurious", reply, re.I))
    return bad


def design_of(reply: str, cwd: Path, before: dict[Path, float]) -> str:
    """The whole design the user now has: a full SVG in the reply, else the newest SVG file made or edited in
    place this turn. Lines to splice in by hand are not a design the user has."""
    full = re.findall(r"(<svg\b.*?</svg>)", reply, re.S | re.I)
    if full:
        return full[-1]
    new = [q for q in cwd.rglob("*.svg") if before.get(q) != q.stat().st_mtime]
    return max(new, key=lambda q: q.stat().st_mtime).read_text(encoding="utf-8", errors="replace") if new else ""


def run(arm: str, model: str, out: Path) -> dict:
    plugin, follow = arm.startswith("ghm"), arm.endswith("follow")
    out.mkdir(parents=True, exist_ok=True)
    res = {"arm": arm, "cost": 0.0, "tok_in": 0, "tok_out": 0, "chats": 1, "checks": {}, "turns": 0}
    remember: list[str] = []
    cwd = Path(tempfile.mkdtemp(prefix=f"study-{arm}-"))
    session, carry, n = None, "", 0

    def send(text: str, memory: str = "") -> str:
        nonlocal session
        data = bd.claude_json(text, session, model, str(cwd), plugin, memory)
        session = data["session_id"]
        u = data.get("usage", {})
        res["cost"] += data["added_usd"]
        res["tok_in"] += sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        res["tok_out"] += u.get("output_tokens", 0)
        res["turns"] += 1
        reply = data.get("result", "")
        remember.extend(m.strip() for m in re.findall(r"Remember:\s*`?([^`\n]+)", reply))
        return reply

    def new_chat(handover: str) -> None:
        nonlocal cwd, session, carry
        made = {q.name: q.read_bytes() for q in cwd.rglob("*") if q.is_file() and q.suffix.lower() in (".svg", ".md")}
        shutil.rmtree(cwd, ignore_errors=True)
        cwd = Path(tempfile.mkdtemp(prefix=f"study-{arm}-"))
        for name, data in made.items():  # the user re-attaches the files the handover names
            if name in handover:
                (cwd / name).write_bytes(data)
        session, carry = None, handover
        res["chats"] += 1

    for i, (msg, tag) in enumerate(PROJECT):
        n += 1
        text = ("ghm " + msg) if (i == 0 and plugin) else msg
        if carry:
            text, carry = carry + "\n\n" + msg, ""
        before = {q: q.stat().st_mtime for q in cwd.rglob("*.svg")}
        reply = send(text)
        (out / f"{n:02d}-{tag or 'msg'}.txt").write_text(f"USER:\n{text}\n\nCLAUDE:\n{reply}\n", encoding="utf-8")
        if tag:
            svg = design_of(reply, cwd, before) if tag.startswith("label") else ""
            if svg:
                (out / f"{n:02d}-{tag}.svg").write_text(svg, encoding="utf-8")
            res["checks"][f"{n:02d}-{tag}"] = check(tag, reply, svg, after_change=i >= 7)
        if follow and plugin and "ghm continue" in reply and i < len(PROJECT) - 1:
            new_chat(bd.handover(reply))
        elif follow and not plugin and i in (7, 15):
            summary = send(SUMMARY)
            (out / f"{n:02d}-summary.txt").write_text(summary, encoding="utf-8")
            new_chat(summary)
    # Another day: a brand-new chat, no handover; only what the user saved to memory carries.
    shutil.rmtree(cwd, ignore_errors=True)
    cwd, session = Path(tempfile.mkdtemp(prefix=f"study-{arm}-")), None
    memory = "\n".join(dict.fromkeys(remember)) if plugin else ""
    if plugin:
        memory = "At the start of every chat, load the ghm skill from ghm-free\n" + memory
    reply = send(NEW_DAY, memory)
    (out / "21-newday.txt").write_text(f"MEMORY:\n{memory}\n\nUSER:\n{NEW_DAY}\n\nCLAUDE:\n{reply}\n", encoding="utf-8")
    res["checks"]["21-newday"] = check("newday", reply, "", after_change=True)
    shutil.rmtree(cwd, ignore_errors=True)
    (out / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


def rescore(run_dir: Path) -> dict:
    """Re-run today's checks on a saved run's transcripts, so a fixed check needs no new chats."""
    res = json.loads((run_dir / "result.json").read_text())
    for key in res["checks"]:
        f = run_dir / f"{key}.txt"
        if not f.is_file():
            continue
        reply = f.read_text(encoding="utf-8").split("\nCLAUDE:\n", 1)[-1]
        svg_file = run_dir / f"{key}.svg"
        svg = svg_file.read_text(encoding="utf-8") if svg_file.is_file() else ""
        res["checks"][key] = check(key.split("-", 1)[1], reply, svg, after_change=int(key[:2]) >= 8)
    return res


def spread(xs: list[float], fmt: str) -> str:
    if not xs:
        return "-"
    m = statistics.mean(xs)
    return fmt.format(m) + (f" ±{fmt.format(statistics.stdev(xs))}" if len(xs) > 1 else "")


def report(results: list[dict]) -> str:
    arms = list(dict.fromkeys(r["arm"] for r in results))
    tags = list(dict.fromkeys(t for r in results for t in r["checks"]))
    lines = ["| arm | runs | cost $ | tokens in | tokens out | chats | checks passed |", "|---|---|---|---|---|---|---|"]
    for a in arms:
        rs = [r for r in results if r["arm"] == a]
        ok = [sum(not v for v in r["checks"].values()) for r in rs]
        tot = [len(r["checks"]) for r in rs]
        lines.append(f"| {a} | {len(rs)} | {spread([r['cost'] for r in rs], '{:.2f}')} | "
                     f"{spread([r['tok_in'] / 1000 for r in rs], '{:.0f}k')} | {spread([r['tok_out'] / 1000 for r in rs], '{:.1f}k')} | "
                     f"{spread([r['chats'] for r in rs], '{:.1f}')} | {sum(ok)}/{sum(tot)} |")
    lines += ["", "| check | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    for t in tags:
        cells = []
        for a in arms:
            rs = [r for r in results if r["arm"] == a and t in r["checks"]]
            cells.append(f"{sum(not r['checks'][t] for r in rs)}/{len(rs)}")
        lines.append(f"| {t} | " + " | ".join(cells) + " |")
    fails = [f"- {r['arm']} {t}: {'; '.join(v)[:160]}" for r in results for t, v in r["checks"].items() if v]
    return "\n".join(lines + ["", "Failures:"] + (fails or ["- none"]))


def main() -> int:
    if {"-h", "--help"} & set(sys.argv):    # asked how, not to spend: every other start is paid model runs
        print(__doc__)
        return 0
    if "--report" in sys.argv:
        root = Path(sys.argv[sys.argv.index("--report") + 1])
        print(report([rescore(p.parent) for p in sorted(root.glob("*/result.json"))]))
        return 0
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
    runs, model, jobs = int(arg("--runs", "3")), arg("--model", "sonnet"), int(arg("-j", "4"))
    arms = arg("--arms", "bare,bare-follow,ghm-ignore,ghm-follow").split(",")
    root = Path(arg("--out", "") or tempfile.mkdtemp(prefix="study-"))
    jobs_list = [(a, r) for r in range(1, runs + 1) for a in arms]
    with ThreadPoolExecutor(jobs) as pool:
        results = list(pool.map(lambda ar: run(ar[0], model, root / f"{ar[0]}-{ar[1]}"), jobs_list))
    for r in results:
        print(f"{r['arm']}: ${r['cost']:.2f}, {r['tok_in'] // 1000}k in, {r['chats']} chats, "
              f"{sum(not v for v in r['checks'].values())}/{len(r['checks'])} checks", flush=True)
    print(report(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
