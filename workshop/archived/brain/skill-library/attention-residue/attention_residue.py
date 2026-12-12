"""attention-residue - unfinished topics a transcript keeps coming back to (backs attention-residue).

    python attention_residue.py --selftest
    python attention_residue.py <transcript file|text> [--opt gap=2] [--json]
Units are lines (turns), or sentences for a single paragraph. Each content word is a topic. A RETURN is a mention
after at least `gap` units without it (the conversation moved on and came back). A topic is CLOSED once a unit that
names it also carries a done word (done, fixed, landed, merged, resolved, shipped, closed, passed, finished, parked).
Residue = topics with >= 2 returns that never close, ranked by returns, then by how recently they were last pulled back.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):          # survey 2026-10-24: some files needed PYTHONIOENCODING=utf-8 to print
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "attention-residue"
DONE = re.compile(r"\b(done|fixed|landed|merged|resolved|shipped|closed|passed|finished|solved|completed|parked)\b", re.I)
FILLER = STOP | {"yes", "okay", "now", "let", "lets", "still", "back", "thing", "think", "said", "want", "need", "get", "got"}
# recheck 2026-10-24: everyday adverbs and verbs ('every', 'never', 'read', 'first') filled the top 10 as "topics"
FILLER |= {"every", "never", "always", "first", "last", "next", "read", "make", "made", "use", "used", "run", "see",
           "look", "like", "one", "two", "new", "way", "sure", "much", "many", "really", "well", "even", "ever", "keep",
           "put", "take", "give", "know", "going", "come", "say", "says", "tell", "ask", "asked", "try", "work", "works",
           "something", "anything", "everything", "nothing", "because", "without", "already", "around", "right", "good",
           "time", "please", "thanks", "can't", "don't", "it's", "i'm", "that's", "what's", "there's", "let's", "yet"}


def apply(subject, kind=None, gap: float = 2, min_returns: float = 2, **opts) -> dict:
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        units = list(val)
    elif k == "text":
        lines = [ln for ln in val.splitlines() if ln.strip()]
        units = lines if len(lines) >= 4 else sentences(val)
    else:
        raise ValueError(f"{NAME} reads a transcript (text or turns), not {k}")
    if len(units) < 3:
        raise ValueError(f"{NAME} needs at least 3 turns or sentences")
    pos, closed = {}, {}
    for i, u in enumerate(units):
        done = bool(DONE.search(u))
        for w in set(words(u)):
            if w in FILLER or len(w) < 3 or DONE.fullmatch(w):
                continue
            pos.setdefault(w, []).append(i)
            if done:
                closed.setdefault(w, i)
    f, closed_n = [], 0
    for w, p in pos.items():
        returns = sum(1 for a, b in zip(p, p[1:]) if b - a > gap)
        if returns < min_returns:
            continue
        if w in closed:
            closed_n += 1
            continue
        f.append({"what": f"'{w}' pulled back {returns}x ({len(p)} mentions, units {p[:8]}), never closed; last at unit {p[-1]}",
                  "topic": w, "returns": returns, "mentions": len(p), "last": p[-1], "first": p[0]})
    f.sort(key=lambda d: (-d["returns"], -d["last"], d["topic"]))
    return view(NAME, "text", f, f"{len(f)} unfinished topics keep pulling attention back across {len(units)} units; "
                f"{closed_n} recurring topics did reach a done word", units=len(units), closed_recurring=closed_n)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: a 7-sentence note has no recurring unfinished topic"] = p["findings"] == [] and p["stats"]["units"] == 7
    t = ["Max: the VPN dropped again during the nightly run", "Claude: rebuilt the cache", "Max: check the screener ranks",
         "Claude: ranks posted", "Max: and the VPN, any idea? the cache too?", "Claude: looking at screener columns",
         "Max: also the docs need a pass", "Claude: the cache refresh is done and merged", "Max: cache looks good",
         "Claude: the VPN might be the router", "Max: write the memo", "Claude: memo drafted"]
    q = apply("\n".join(t))
    topics = {d["topic"]: d for d in q["findings"]}
    ok["planted: 'vpn' returns twice and is never closed, so it is residue and ranks first"] = (
        "vpn" in topics and topics["vpn"]["returns"] == 2 and q["findings"][0]["topic"] == "vpn")
    ok["planted: 'cache' recurs but reaches 'done and merged', so it is closed"] = "cache" not in topics and q["stats"]["closed_recurring"] >= 1
    ok["speaker labels that alternate every turn are never residue"] = "max" not in topics and "claude" not in topics
    noise = apply("\n".join(f"line {i}: every time we never read it first" if i % 4 == 0 else f"other {i}" for i in range(16)))
    ok["recheck 2026-10-24: everyday words (every, never, read, first) are not topics"] = not (
        {"every", "never", "read", "first", "time"} & {d["topic"] for d in noise["findings"]})
    ok["adjacent mentions are not returns (gap rule)"] = apply("a vpn\nb vpn\nc vpn\nd vpn")["findings"] == []
    ok["a larger gap demands longer absences"] = "vpn" not in {d["topic"] for d in apply("\n".join(t), gap=4)["findings"]}
    try:
        apply([1.0, 2.0, 3.0])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
