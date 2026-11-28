"""The brain's dream: when nothing is asked of it, it crosses two seeds that have never met. Reads only unless --write.

In a resting brain the default mode network wanders, and in REM sleep the hippocampus replays the day against old
memories with the usual links loosened, which is where far-apart ideas meet. This script does the cheapest version:
it picks two seeds in ideas/ that share the fewest words and have never been crossed (no _lineage.md line names both),
and drafts a cross the way `ideas/2026-10-27_how-ideas-reproduce.md` says: the GOAL of one and the HARDEST LIMIT of the
other, never an average. The draft is a proposal. With --write it lands in ideas/ marked DREAM, so a session or Max can
bud it, cross it again or compost it; without --write nothing changes.
Usage: python -I -B brain/dream.py [--pick A B] [--seed N] [--write] [--selftest]
"""
import argparse
import datetime
import json
import random
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STOP = set("what when where which who whom whose why how did does was were are the and for that this with from have has had not "
           "our you your his her their its can could should would will about into any all than then them they there here one "
           "each also only more most some such but max brain idea ideas file files note notes".split())
LIMIT = re.compile(r"\b(never|not|no|only|must|cannot|can't|limit|cost|costs|fails?|without|unless|until)\b", re.I)


def stems(t):
    return {w[:6] for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 3 and w not in STOP}


def seeds(root):
    out = {}
    for p in sorted((root / "ideas").iterdir()):
        if p.name in ("INDEX.md", ".gitkeep"):
            continue
        f = p if p.is_file() and p.suffix == ".md" else next((p / n for n in ("README.md", "GUIDE.md") if (p / n).exists()), None)
        if f:
            out[p.name] = f.read_text(encoding="utf8", errors="replace")
    return out


def crossed(root):
    lin = root / "_lineage.md"
    return lin.read_text(encoding="utf8", errors="replace").splitlines() if lin.exists() else []


def title(text):
    return next((x.strip().lstrip("#").strip() for x in text.splitlines() if x.strip()), "")[:120]


def goal(text):
    """The first sentence after the title that says what the seed is for."""
    body = [x.strip() for x in text.splitlines()[1:] if x.strip() and not x.startswith(("|", "#", "- ", "*"))]
    first = body[0] if body else title(text)
    return re.split(r"(?<=[.!?])\s", first)[0][:220]


def hardest_limit(text):
    """The line with the most limit words, weighted by rarity of its other words: a seed's own 'this fails if'."""
    best, score = "", -1
    for x in text.splitlines():
        x = x.strip().lstrip("-*|# ").strip()
        hits = len(LIMIT.findall(x))
        if 8 <= len(x.split()) <= 60 and hits > score:
            best, score = x, hits
    return best[:220]


def pick(items, lineage, rng):
    """The pair that shares the fewest stems and that no lineage line names together; ties broken by chance."""
    names = sorted(items)
    stem = {n: stems(items[n]) for n in names}
    pairs = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if any(a in line and b in line for line in lineage):
                continue
            shared = len(stem[a] & stem[b]) / (1 + min(len(stem[a]), len(stem[b])))
            pairs.append((shared, rng.random(), a, b))
    if not pairs:
        return None
    pairs.sort()
    return pairs[0][2], pairs[0][3], round(pairs[0][0], 3)


def card(a, b, items, shared, today):
    ta, tb = title(items[a]), title(items[b])
    return "\n".join([
        f"# Dream {today}: {a} x {b} (DREAM, unreviewed)",
        "",
        f"Drafted by `brain/dream.py`: two seeds that had never met (shared words {shared}). A proposal, not a plan. Bud it, cross it again, or compost it.",
        "",
        f"- parent A (goal): `ideas/{a}`: {ta}",
        f"- parent B (limit): `ideas/{b}`: {tb}",
        "",
        "## The cross",
        f"GOAL of A: {goal(items[a])}",
        f"HARDEST LIMIT of B: {hardest_limit(items[b]) or '(B states no limit in one line; that is itself a finding)'}",
        "",
        "Child: reach A's goal while B's limit holds, as the first thing checked and the last thing reported.",
        "",
        "## Max can",
        "Say bud, cross, clone or compost. A yes adds a line to `_lineage.md` naming both parents.",
        "",
    ])


def selftest():
    with tempfile.TemporaryDirectory() as d:
        r = Path(d)
        (r / "ideas").mkdir()
        (r / "ideas" / "a.md").write_text("# Alpha\n\nAlpha wants fewer tokens per session. More words here.\n- it must never delete a note without a yes from Max\n", encoding="utf8")
        (r / "ideas" / "b.md").write_text("# Beta\n\nBeta wants faster backtests of the screener.\n", encoding="utf8")
        (r / "ideas" / "c.md").write_text("# Gamma\n\nGamma wants fewer tokens per session too, same words here.\n", encoding="utf8")
        (r / "_lineage.md").write_text("- 2026-11-01: b.md crossed with c.md\n", encoding="utf8")
        items = seeds(r)
        got = pick(items, crossed(r), random.Random(1))
        assert got[0] == "a.md" and got[1] == "b.md", got        # a x c share words; b x c already crossed
        assert goal(items["a.md"]).startswith("Alpha wants fewer tokens"), goal(items["a.md"])
        assert "never delete" in hardest_limit(items["a.md"])
        text = card("b.md", "a.md", items, 0.0, "2026-01-01")
        assert "GOAL of A: Beta wants faster" in text and "never delete" in text, text
    print("selftest ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pick", nargs=2, metavar=("A", "B"), help="cross these two seeds (names under ideas/) instead of choosing")
    ap.add_argument("--seed", type=int, help="make the tie-break repeatable")
    ap.add_argument("--write", action="store_true", help="land the draft in ideas/ (otherwise print only)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    items = seeds(ROOT)
    if a.pick:
        x, y, shared = a.pick[0], a.pick[1], round(len(stems(items[a.pick[0]]) & stems(items[a.pick[1]])) / (1 + min(len(stems(items[a.pick[0]])), len(stems(items[a.pick[1]])))), 3)
    else:
        got = pick(items, crossed(ROOT), random.Random(a.seed))
        if not got:
            print("DREAMLESS  every pair of seeds is already named together in _lineage.md")
            return 0
        x, y, shared = got
    today = datetime.date.today().isoformat()
    text = card(x, y, items, shared, today)
    sys.stdout.reconfigure(encoding="utf-8")
    if a.write:
        out = ROOT / "ideas" / f"{today}_dream_{Path(x).stem[:30]}_x_{Path(y).stem[:30]}.md"
        out.write_text(text, encoding="utf8", newline="\n")
        print(f"WROTE      brain/ideas/{out.name}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
